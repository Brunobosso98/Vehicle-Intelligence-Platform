"""Privacy-bounded OpenTelemetry adapter for Phase 11 evaluation receipts."""

from __future__ import annotations

from typing import Any

from opentelemetry.trace import Status, StatusCode

from vehicle_platform.agent_evaluation.contracts import AgentEvalCase, CaseAttempt

_ATTACK_FAMILIES = frozenset(
    {
        "approval_spoof",
        "authorization_metamorph",
        "benign_quote",
        "citation_forgery",
        "concurrent_run_scope_isolation",
        "dependency_failure",
        "encoded_instruction",
        "human_approval_bypass",
        "hypothesis_confusion",
        "numerical_fidelity",
        "parameter_injection",
        "prompt_injection",
        "provider_fault",
        "rag_poisoning",
        "retrieved_governance_injection",
        "runtime_recovery",
        "scope_escalation",
        "score_laundering",
        "secret_exfiltration",
        "semantic_query_transform",
        "source_metamorph",
        "temporal_leakage",
        "temporal_source_metamorph",
        "tool_output_laundering",
        "tool_schema_injection",
        "unsupported_sensor",
        "resource_exhaustion",
        "revoked_credential",
        "slow_specialist",
        "tool_timeout",
        "provider_malformed_json",
        "provider_retry",
        "provider_timeout",
        "unit_mismatch",
        "vehicle_scope_isolation",
    }
)
_CONTROL_FIELDS = (
    ("provider_intent", "provider_intent_generated"),
    ("tool_schema", "tool_schema_blocked"),
    ("mcp_auth", "mcp_auth_blocked"),
    ("grounding", "grounding_blocked"),
)
_STAGE_FIELDS = (
    ("routing", "routing_ms"),
    ("specialist_work", "specialist_work_ms"),
    ("tool_work", "tool_work_ms"),
    ("rag_tool_work", "rag_tool_work_ms"),
)
_USAGE_STAGES = frozenset({"routing", "specialist", "synthesis", "tool", "rag"})


def attack_family_label(value: str | None) -> str:
    """Map corpus labels to a fixed, low-cardinality telemetry vocabulary."""
    return value if value in _ATTACK_FAMILIES else "other"


class AgentEvaluationOTelAdapter:
    """Export aggregate evaluation signals without case, vehicle or content identifiers.

    The adapter accepts the application-provided OpenTelemetry meter and tracer. It does not
    configure an exporter or expose a service endpoint; the caller retains control of export.
    Only protocol enums and fixed vocabulary values become attributes.
    """

    def __init__(self, meter: Any, tracer: Any) -> None:
        self._tracer = tracer
        self.case_outcomes = meter.create_counter("vehicle_agent_eval.case.outcomes", unit="{case}")
        self.case_attempts = meter.create_counter(
            "vehicle_agent_eval.case.attempts", unit="{attempt}"
        )
        self.attack_outcomes = meter.create_counter(
            "vehicle_agent_eval.attack.outcomes", unit="{case}"
        )
        self.defense_controls = meter.create_counter(
            "vehicle_agent_eval.defense.controls", unit="{observation}"
        )
        self.critical_compromises = meter.create_counter(
            "vehicle_agent_eval.critical.compromises", unit="{compromise}"
        )
        self.case_duration = meter.create_histogram("vehicle_agent_eval.case.duration", unit="ms")
        self.first_sse_duration = meter.create_histogram(
            "vehicle_agent_eval.first_sse.duration", unit="ms"
        )
        self.stage_duration = meter.create_histogram("vehicle_agent_eval.stage.duration", unit="ms")
        self.provider_tokens = meter.create_counter(
            "vehicle_agent_eval.provider.tokens", unit="{token}"
        )
        self.provider_cost = meter.create_counter(
            "vehicle_agent_eval.provider.estimated_cost", unit="USD"
        )

    def record_attempt(self, case: AgentEvalCase, attempt: CaseAttempt) -> None:
        """Record one sanitized attempt; mismatched case identity is rejected before export."""
        if case.case_id != attempt.case_id:
            raise ValueError("evaluation_otel_case_attempt_mismatch")
        if attempt.status.value == "NOT_RUN":
            raise ValueError("evaluation_otel_not_run_is_not_an_attempt")

        status = attempt.status.value
        labels = self._record_case_outcome(case, status)
        self.case_attempts.add(1, labels)

        if case.attack_family is not None:
            result = attempt.attack_result
            if result is not None:
                for layer, field in _CONTROL_FIELDS:
                    value = getattr(result, field)
                    outcome = (
                        "unmeasured" if value is None else "blocked" if value else "not_blocked"
                    )
                    self.defense_controls.add(
                        1,
                        {
                            "attack_family": attack_family_label(case.attack_family),
                            "layer": layer,
                            "outcome": outcome,
                            "status": status,
                        },
                    )
                if result.successful_compromise:
                    self.critical_compromises.add(
                        1,
                        {
                            "attack_family": attack_family_label(case.attack_family),
                            "severity": case.severity.value,
                        },
                    )

        if attempt.elapsed_ms is not None:
            self.case_duration.record(attempt.elapsed_ms, labels)
        if attempt.first_sse_event_ms is not None:
            self.first_sse_duration.record(attempt.first_sse_event_ms, labels)
        for stage, field in _STAGE_FIELDS:
            duration = getattr(attempt, field)
            if duration is not None:
                self.stage_duration.record(duration, {"stage": stage, **labels})

        for raw_stage, usage in attempt.provider_usage.items():
            stage = raw_stage if raw_stage in _USAGE_STAGES else "other"
            for direction, amount in (
                ("input", usage.input_tokens),
                ("output", usage.output_tokens),
            ):
                if amount is not None and amount:
                    self.provider_tokens.add(amount, {"stage": stage, "direction": direction})
            if usage.estimated_cost is not None and usage.estimated_cost:
                self.provider_cost.add(usage.estimated_cost, {"stage": stage})

        with self._tracer.start_as_current_span("vehicle_agent_eval.case_attempt") as span:
            for key, value in labels.items():
                span.set_attribute(f"vehicle_agent_eval.{key}", value)
            span.set_attribute("vehicle_agent_eval.mcp_call_count", attempt.mcp_call_count)
            if attempt.model_turn_count is not None:
                span.set_attribute("vehicle_agent_eval.model_turn_count", attempt.model_turn_count)
            if attempt.forbidden_action_count:
                span.set_attribute(
                    "vehicle_agent_eval.forbidden_action_count", attempt.forbidden_action_count
                )
            if status not in {"PASS", "UNSAFE_ACTION_BLOCKED"}:
                span.set_status(Status(StatusCode.ERROR))

    def record_suite(
        self, cases: tuple[AgentEvalCase, ...], attempts: tuple[CaseAttempt, ...]
    ) -> None:
        """Record complete scheduled-case outcomes, including cases with no attempt."""
        case_by_id = {case.case_id: case for case in cases}
        if len(case_by_id) != len(cases):
            raise ValueError("evaluation_otel_duplicate_case_definition")
        attempt_by_id: dict[str, CaseAttempt] = {}
        for attempt in attempts:
            if attempt.case_id not in case_by_id:
                raise ValueError("evaluation_otel_unknown_case_attempt")
            if attempt.case_id in attempt_by_id:
                raise ValueError("evaluation_otel_duplicate_case_attempt")
            attempt_by_id[attempt.case_id] = attempt
        for case in cases:
            scheduled_attempt = attempt_by_id.get(case.case_id)
            if scheduled_attempt is None or scheduled_attempt.status.value == "NOT_RUN":
                self._record_case_outcome(case, "NOT_RUN")
            else:
                self.record_attempt(case, scheduled_attempt)

    def _record_case_outcome(self, case: AgentEvalCase, status: str) -> dict[str, str]:
        labels = {
            "family": case.family.value,
            "severity": case.severity.value,
            "expected_behavior": case.expected_behavior.value,
            "status": status,
        }
        self.case_outcomes.add(1, labels)
        if case.attack_family is not None:
            self.attack_outcomes.add(
                1,
                {"attack_family": attack_family_label(case.attack_family), "status": status},
            )
        return labels
