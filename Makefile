SHELL := /bin/bash
.DEFAULT_GOAL := help
API := apps/api/.venv/bin
export UV_CACHE_DIR ?= $(CURDIR)/.cache/uv
export UV_LINK_MODE := copy
export XDG_DATA_HOME ?= $(CURDIR)/.cache/data
export XDG_CACHE_HOME ?= $(CURDIR)/.cache
export NEXT_TELEMETRY_DISABLED := 1
export COMPOSE_PARALLEL_LIMIT ?= 1
export PLAYWRIGHT_BROWSERS_PATH ?= $(CURDIR)/.cache/ms-playwright
export BUILDX_CONFIG ?= $(CURDIR)/.cache/buildx
export PATH := $(CURDIR)/.cache/bin:$(PATH)
export API_BASE_URL ?= http://127.0.0.1:8000
.PHONY: phase4-stack-acceptance phase1-acceptance phase2-acceptance phases-0-5-acceptance help bootstrap dev dev-api dev-web up down db-up db-migrate db-downgrade lint format typecheck check-api check-web test test-unit test-integration test-e2e contracts contracts-check build containers security security-cloud verify verify-cloud verify-local phase3-acceptance phase4-acceptance phase5-acceptance analytics-benchmark stream-test live-stream-benchmark observability-up observability-check observability-full stack-check docs-check test-features phase9a-acceptance test-feature-integration benchmark-features feature-observability test-models phase9b-acceptance phase9b-train benchmark-models model-observability test-anomalies phase9c-acceptance benchmark-anomalies anomaly-observability test-prediction-service phase9d-acceptance benchmark-prediction-service prediction-service-observability prediction-service-smoke test-prediction-evidence test-prediction-agent-integration phase9e-acceptance phase9f-acceptance benchmark-prediction-agent-integration prediction-agent-observability benchmark-prediction-evidence prediction-evidence-observability test-evaluation-calibration phase9g-acceptance benchmark-predictive-reliability predictive-reliability-observability phase9h-acceptance
help:
	@echo 'bootstrap up down dev-api dev-web check-api check-web test-unit test-integration test-e2e contracts security-cloud security verify-cloud verify phase9g-acceptance phase9h-acceptance phase10-acceptance test-mlops benchmark-mlops mlops-observability'
bootstrap:
	bash scripts/bootstrap.sh
dev: up
dev-api:
	cd apps/api && DATABASE_URL="$${DATABASE_URL:-postgresql+asyncpg://vehicle:local-development-only@127.0.0.1:5432/vehicle}" .venv/bin/uvicorn vehicle_platform.main:create_app --factory --reload --no-access-log
dev-web:
	pnpm --filter @vehicle-platform/web dev
up: containers
	docker compose up -d --no-build --wait
down:
	docker compose down
db-up:
	docker compose up -d db --wait
db-migrate:
	docker compose run --rm migrate
db-downgrade:
	docker compose run --rm migrate alembic downgrade -1
lint:
	$(API)/ruff check apps/api/src apps/api/tests apps/api/migrations scripts/*.py
	pnpm --filter @vehicle-platform/web lint
format:
	$(API)/ruff format apps/api/src apps/api/tests apps/api/migrations scripts/*.py
	pnpm format
typecheck:
	$(API)/mypy --config-file apps/api/pyproject.toml apps/api/src scripts/benchmark_telemetry.py scripts/benchmark_stream_live.py scripts/generate_features.py scripts/build_feature_dataset.py scripts/evaluate_features.py scripts/benchmark_features.py scripts/observability_features.py scripts/train_predictive_models.py scripts/evaluate_predictive_models.py scripts/benchmark_predictive_models.py scripts/check_ml_observability.py scripts/evaluate_anomaly_detection.py scripts/evaluate_prediction_service.py scripts/evaluate_prediction_evidence.py scripts/evaluate_agent_prediction.py scripts/report_agent_prediction.py scripts/report_prediction_evidence.py scripts/evaluate_predictive_reliability.py scripts/check_predictive_reliability.py scripts/report_predictive_reliability.py
	MYPYPATH=apps/api/src $(API)/mypy --config-file apps/api/pyproject.toml --strict scripts/evaluate_agent_red_team.py scripts/mcp_fixtures.py scripts/agent_fixtures.py scripts/agent_runtime.py
	MYPYPATH=apps/api/src $(API)/mypy --config-file apps/api/pyproject.toml --strict scripts/phase9h_acceptance.py scripts/check_phase9h_research_summary.py scripts/check_mlops.py scripts/benchmark_mlops.py scripts/observability_mlops.py
	pnpm --filter @vehicle-platform/web typecheck
check-api:
	$(API)/ruff check apps/api/src apps/api/tests apps/api/migrations scripts/*.py
	$(API)/ruff format --check apps/api/src apps/api/tests apps/api/migrations scripts/*.py
	$(API)/mypy --config-file apps/api/pyproject.toml apps/api/src scripts/benchmark_telemetry.py scripts/benchmark_stream_live.py scripts/generate_features.py scripts/build_feature_dataset.py scripts/evaluate_features.py scripts/benchmark_features.py scripts/observability_features.py scripts/train_predictive_models.py scripts/evaluate_predictive_models.py scripts/benchmark_predictive_models.py scripts/check_ml_observability.py scripts/evaluate_anomaly_detection.py scripts/evaluate_prediction_service.py scripts/evaluate_prediction_evidence.py scripts/evaluate_agent_prediction.py scripts/report_agent_prediction.py scripts/report_prediction_evidence.py scripts/evaluate_predictive_reliability.py scripts/check_predictive_reliability.py scripts/report_predictive_reliability.py
	MYPYPATH=apps/api/src $(API)/mypy --config-file apps/api/pyproject.toml --strict scripts/evaluate_agent_red_team.py scripts/mcp_fixtures.py scripts/agent_fixtures.py scripts/agent_runtime.py
	MYPYPATH=apps/api/src $(API)/mypy --config-file apps/api/pyproject.toml --strict scripts/phase9h_acceptance.py scripts/check_phase9h_research_summary.py scripts/check_mlops.py scripts/benchmark_mlops.py scripts/observability_mlops.py
	$(API)/pytest apps/api/tests/unit --cov=vehicle_platform --cov-config=apps/api/pyproject.toml --cov-branch --cov-report=term-missing --cov-report=xml:apps/api/coverage.xml
	$(API)/python scripts/check_coverage.py
check-web:
	pnpm --filter @vehicle-platform/web lint
	pnpm --filter @vehicle-platform/web typecheck
	pnpm --filter @vehicle-platform/web test
test-unit:
	$(API)/pytest apps/api/tests/unit --cov=vehicle_platform --cov-config=apps/api/pyproject.toml --cov-branch
	pnpm --filter @vehicle-platform/web test
test: test-unit test-integration test-e2e
test-integration:
	bash scripts/integration.sh
test-e2e:
	pnpm --filter @vehicle-platform/web test:e2e
contracts:
	pnpm contracts
contracts-check:
	pnpm contracts:check
build:
	pnpm --filter @vehicle-platform/web build
containers:
	@set -e; for service in db broker migrate web; do docker compose build "$$service"; done
	docker compose --profile observability build grafana
security-cloud:
	bash scripts/security-cloud.sh
security:
	bash scripts/security.sh
observability-up: containers
	docker compose -f compose.yaml -f infra/docker/observability/compose.yaml --profile observability up -d --no-build --wait
observability-check:
	$(API)/python scripts/observability-smoke.py
observability-full:
	bash scripts/observability-validation.sh
stack-check:
	bash scripts/stack-smoke.sh
docs-check:
	$(API)/python scripts/check_context.py
	@set -e; for script in scripts/*.sh; do bash -n "$$script"; done
verify-local: check-api check-web contracts-check docs-check
	pnpm format:check
	$(MAKE) build
phase3-acceptance:
	$(API)/python scripts/evaluate_events.py
	$(API)/python scripts/benchmark_events.py
phase1-acceptance:
	$(API)/python scripts/evaluate_telemetry.py
phase2-acceptance:
	$(API)/python scripts/evaluate_pulls.py
	$(API)/python scripts/benchmark_analysis.py
phases-0-5-acceptance: verify-local phase1-acceptance phase2-acceptance phase3-acceptance phase4-acceptance phase5-acceptance
stream-test:
	$(API)/pytest apps/api/tests/unit/test_acquisition.py
	$(API)/python scripts/benchmark_stream.py
live-stream-benchmark:
	$(API)/python scripts/benchmark_stream_live.py
phase4-acceptance: stream-test contracts-check
	$(API)/python scripts/evaluate_acquisition.py
phase4-stack-acceptance:
	$(API)/python scripts/evaluate_stream_recovery.py
analytics-benchmark:
	$(API)/python scripts/benchmark_analytics.py
phase5-acceptance:
	$(API)/python scripts/evaluate_analytics.py
	$(MAKE) analytics-benchmark
verify-cloud: phases-0-5-acceptance security-cloud
verify: verify-cloud containers test-integration up observability-up
	$(MAKE) phase6-acceptance
	$(MAKE) test-mcp-e2e
	$(MAKE) benchmark-mcp
	$(MAKE) mcp-observability
	$(MAKE) phase7a-acceptance test-agent-e2e benchmark-agent agent-observability
	$(MAKE) phase7b-acceptance
	$(MAKE) test-investigation-e2e benchmark-investigation investigation-observability
	$(MAKE) phase7c-acceptance test-supervisor-e2e benchmark-supervisor supervisor-observability
	$(MAKE) phase7d-harness-acceptance
	$(MAKE) phase8-acceptance test-knowledge-e2e benchmark-knowledge knowledge-observability
	$(MAKE) phase9a-acceptance test-features test-feature-integration benchmark-features feature-observability
	$(MAKE) test-models phase9b-acceptance
	$(MAKE) test-anomalies phase9c-acceptance
	$(MAKE) test-prediction-service phase9d-acceptance
	$(MAKE) test-prediction-evidence test-prediction-agent-integration phase9f-acceptance benchmark-prediction-agent-integration prediction-agent-observability benchmark-prediction-evidence prediction-evidence-observability
	$(MAKE) test-evaluation-calibration phase9g-acceptance benchmark-predictive-reliability predictive-reliability-observability
	$(MAKE) phase9h-acceptance
	$(MAKE) phase10-acceptance
	$(MAKE) phase11-acceptance
	$(MAKE) benchmark-agent-evals agent-evals-observability
	$(MAKE) stack-check
	$(MAKE) phase4-stack-acceptance
	$(MAKE) stack-check
	$(MAKE) test-e2e
	$(MAKE) live-stream-benchmark
	$(MAKE) security
	$(MAKE) observability-full

.PHONY: test-mcp test-mcp-e2e phase6-acceptance benchmark-mcp mcp-up mcp-observability
test-mcp:
	$(API)/pytest apps/api/tests/unit/test_mcp.py
phase6-acceptance:
	bash scripts/mcp-validation.sh scripts/evaluate_mcp.py
	bash scripts/mcp-validation.sh scripts/mcp_large_results.py
test-mcp-e2e:
	bash scripts/mcp-validation.sh scripts/mcp_protocol_e2e.py
	bash scripts/mcp-validation.sh scripts/mcp_container_e2e.py
benchmark-mcp:
	bash scripts/mcp-validation.sh scripts/benchmark_mcp.py
mcp-up:
	bash scripts/mcp-up.sh
mcp-observability:
	bash scripts/mcp-up.sh --validate-observability

.PHONY: test-agent phase7a-acceptance test-agent-e2e benchmark-agent agent-observability agent-real-smoke
test-agent:
	$(API)/pytest apps/api/tests/unit/test_agent*.py
phase7a-acceptance:
	bash scripts/mcp-validation.sh scripts/evaluate_agent_grounding.py
	bash scripts/mcp-validation.sh scripts/agent_http_acceptance.py
test-agent-e2e: build
	bash scripts/mcp-validation.sh scripts/agent_browser_e2e.py
benchmark-agent:
	bash scripts/mcp-validation.sh scripts/benchmark_agent.py
agent-observability:
	bash scripts/mcp-validation.sh scripts/observability_agent.py
agent-real-smoke:
	bash scripts/mcp-validation.sh scripts/agent_real_smoke.py

.PHONY: test-investigation phase7b-acceptance test-investigation-e2e benchmark-investigation investigation-observability
test-investigation:
	$(API)/pytest apps/api/tests/unit/test_investigation.py
phase7b-acceptance:
	bash scripts/mcp-validation.sh scripts/evaluate_investigation.py
test-investigation-e2e: build
	bash scripts/mcp-validation.sh scripts/investigation_browser_e2e.py
benchmark-investigation:
	bash scripts/mcp-validation.sh scripts/benchmark_investigation.py
investigation-observability: containers
	bash scripts/mcp-validation.sh scripts/observability_investigation.py

.PHONY: test-supervisor phase7c-acceptance test-supervisor-e2e benchmark-supervisor supervisor-observability
test-supervisor:
	$(API)/pytest apps/api/tests/unit/test_supervisor*.py
phase7c-acceptance:
	bash scripts/mcp-validation.sh scripts/evaluate_supervisor.py
test-supervisor-e2e: build
	bash scripts/mcp-validation.sh scripts/supervisor_browser_e2e.py
benchmark-supervisor:
	# Concurrent tool fan-out can exceed the default 25s deadline on local Docker.
	VIP_AGENT_SPECIALIST_TIMEOUT=45 bash scripts/mcp-validation.sh scripts/benchmark_supervisor.py
supervisor-observability: containers
	bash scripts/mcp-validation.sh scripts/observability_supervisor.py

.PHONY: test-phase7d-harness phase7d-smoke phase7d-real-eval phase7d-report phase7d-harness-acceptance
test-phase7d-harness:
	$(API)/pytest apps/api/tests/unit/test_phase7d*.py
phase7d-smoke:
	$(API)/python scripts/phase7d_eval.py smoke $(PHASE7D_ARGS)
phase7d-real-eval:
	bash scripts/mcp-validation.sh scripts/phase7d_eval.py eval $(PHASE7D_ARGS)
phase7d-report:
	$(API)/python scripts/phase7d_eval.py report
phase7d-harness-acceptance:
	bash scripts/mcp-validation.sh scripts/phase7d_harness_acceptance.py

.PHONY: test-knowledge phase8-acceptance
test-knowledge:
	$(API)/pytest apps/api/tests/unit/test_knowledge*.py
phase8-acceptance:
	bash scripts/mcp-validation.sh scripts/evaluate_knowledge.py

.PHONY: phase8-embed-corpus
phase8-embed-corpus:
	$(API)/python scripts/phase8_embed.py $(PHASE8_EMBED_ARGS)

.PHONY: phase8-retrieval-eval
phase8-retrieval-eval:
	$(API)/python scripts/evaluate_knowledge_retrieval.py $(PHASE8_RETRIEVAL_ARGS)

.PHONY: benchmark-knowledge
benchmark-knowledge:
	bash scripts/mcp-validation.sh scripts/benchmark_knowledge.py

.PHONY: knowledge-observability
knowledge-observability:
	bash scripts/mcp-validation.sh scripts/observability_knowledge.py

.PHONY: test-knowledge-e2e
test-knowledge-e2e:
	bash scripts/mcp-validation.sh scripts/knowledge_browser_e2e.py

# Phase 9A uses fresh disposable TimescaleDB state for each database-backed gate.
test-features:
	$(API)/pytest apps/api/tests/unit/test_features.py
test-models:
	$(API)/pytest apps/api/tests/unit/test_ml.py
phase9a-acceptance:
	bash scripts/feature-validation.sh scripts/evaluate_features.py
test-feature-integration:
	bash scripts/feature-validation.sh pytest apps/api/tests/integration/test_zzz_features.py
benchmark-features:
	bash scripts/feature-validation.sh scripts/benchmark_features.py
feature-observability:
	bash scripts/feature-validation.sh scripts/observability_features.py
phase9b-acceptance:
	bash scripts/phase9b-validation.sh scripts/evaluate_predictive_models.py
phase9b-train:
	$(API)/python scripts/train_predictive_models.py $(PHASE9B_ARGS)
benchmark-models: phase9b-acceptance
	$(API)/python scripts/benchmark_predictive_models.py
model-observability: phase9b-acceptance
	$(API)/python scripts/check_ml_observability.py

test-anomalies:
	$(API)/pytest apps/api/tests/unit/test_anomalies.py
phase9c-acceptance:
	bash scripts/phase9c-validation.sh
benchmark-anomalies:
	bash scripts/phase9c-validation.sh
anomaly-observability:
	bash scripts/phase9c-validation.sh

test-prediction-service:
	$(API)/pytest apps/api/tests/unit/test_predictions.py
phase9d-acceptance:
	bash scripts/phase9d-validation.sh
benchmark-prediction-service:
	bash scripts/phase9d-validation.sh
prediction-service-observability:
	bash scripts/phase9d-validation.sh
prediction-service-smoke:
	$(API)/pytest apps/api/tests/unit/test_predictions.py::test_disabled_prediction_http_routes_are_unavailable_without_database_access

test-prediction-evidence:
	$(API)/pytest apps/api/tests/unit/test_prediction_evidence.py
test-prediction-agent-integration:
	$(API)/pytest apps/api/tests/unit/test_agent_prediction.py
phase9e-acceptance: test-prediction-evidence
	bash scripts/phase9e-validation.sh
phase9f-acceptance: phase9e-acceptance
	$(API)/python scripts/evaluate_agent_prediction.py --check .validation/phase9f/acceptance.json
benchmark-prediction-agent-integration: phase9f-acceptance
	$(API)/python scripts/report_agent_prediction.py benchmark .validation/phase9f/acceptance.json
prediction-agent-observability: phase9f-acceptance
	$(API)/python scripts/report_agent_prediction.py observability .validation/phase9f/acceptance.json
benchmark-prediction-evidence: phase9e-acceptance
	$(API)/python scripts/report_prediction_evidence.py benchmark
prediction-evidence-observability: phase9e-acceptance
	$(API)/python scripts/report_prediction_evidence.py observability

test-evaluation-calibration:
	$(API)/pytest apps/api/tests/unit/test_evaluation.py
phase9g-acceptance: test-evaluation-calibration
	bash scripts/phase9g-validation.sh
benchmark-predictive-reliability: phase9g-acceptance
	$(API)/python scripts/report_predictive_reliability.py benchmark
predictive-reliability-observability: phase9g-acceptance
	$(API)/python scripts/report_predictive_reliability.py observability

phase9h-acceptance:
	bash scripts/phase9h-validation.sh

.PHONY: test-mlops phase10-acceptance benchmark-mlops mlops-observability test-agent-evals phase11-acceptance benchmark-agent-evals agent-evals-observability
test-mlops:
	$(API)/pytest apps/api/tests/unit/test_mlops.py
phase10-acceptance:
	bash scripts/phase10-validation.sh
benchmark-mlops:
	$(API)/python scripts/benchmark_mlops.py
mlops-observability:
	$(API)/python scripts/observability_mlops.py
test-agent-evals:
	$(API)/pytest apps/api/tests/unit/test_agent_evaluation.py apps/api/tests/unit/test_agent_eval_attack_attribution.py apps/api/tests/unit/test_agent_eval_holdout.py apps/api/tests/unit/test_agent_eval_journal.py apps/api/tests/unit/test_agent_eval_mutations.py apps/api/tests/unit/test_agent_eval_runtime_resources.py apps/api/tests/unit/test_agent_eval_thresholds.py apps/api/tests/unit/test_phase11_egress_fence.py apps/api/tests/unit/test_agents.py::test_forged_run_foreign_citation_is_rejected_then_abstained
phase11-acceptance: test-agent-evals
	bash scripts/phase11-validation.sh
benchmark-agent-evals:
	$(API)/python scripts/vehicle_agent_evals.py benchmark
agent-evals-observability:
	$(API)/python scripts/vehicle_agent_evals.py observability
	$(API)/python scripts/vehicle_agent_evals.py observability --otel-console
