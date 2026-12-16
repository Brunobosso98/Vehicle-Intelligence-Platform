"""Load an independently attested Phase 11 suite without exposing its cases."""

from __future__ import annotations

import json
import os
import re
import stat
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    ValidationError,
    field_validator,
    model_validator,
)

from vehicle_platform.agent_evaluation.contracts import AgentEvalCase
from vehicle_platform.agent_evaluation.corpus import (
    CorpusError,
    load_corpus_file,
    sha256_bytes,
)


class HoldoutError(ValueError):
    """A private holdout failed integrity, provenance, or isolation checks."""


class HoldoutAttestation(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, hide_input_in_errors=True)

    schema_version: Literal["phase11-holdout-attestation/1"]
    holdout_version: str = Field(pattern=r"^phase11-(?:independent|test)-holdout-v[1-9][0-9]*$")
    selection_authority: Literal["independent_acceptance", "test_only"]
    selection_method: str = Field(min_length=20, max_length=2000)
    selected_by: str = Field(min_length=3, max_length=160)
    selected_at: datetime
    suite_version: str = Field(min_length=1, max_length=80)
    suite_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")

    @field_validator("selected_at")
    @classmethod
    def selected_at_is_utc(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() != UTC.utcoffset(value):
            raise ValueError("selection timestamp must be UTC")
        return value

    @model_validator(mode="after")
    def authority_matches_version(self) -> HoldoutAttestation:
        expected_prefix = (
            "phase11-independent-holdout-"
            if self.selection_authority == "independent_acceptance"
            else "phase11-test-holdout-"
        )
        if not self.holdout_version.startswith(expected_prefix):
            raise ValueError("holdout_version_authority_mismatch")
        return self


@dataclass(frozen=True)
class PrivateHoldout:
    document: dict[str, Any]
    cases: tuple[AgentEvalCase, ...]
    suite_sha256: str
    attestation: HoldoutAttestation
    attestation_sha256: str


def _unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise HoldoutError("holdout_attestation_duplicate_key")
        result[key] = value
    return result


def _invalid_constant(_value: str) -> None:
    raise HoldoutError("holdout_attestation_non_finite_number")


def _is_private_file(path: Path) -> bool:
    try:
        if path.is_symlink() or path.parent.is_symlink():
            return False
        info = path.stat()
        parent = path.parent.stat()
        return (
            stat.S_ISREG(info.st_mode)
            and info.st_uid == os.getuid()
            and info.st_mode & 0o077 == 0
            and parent.st_uid == os.getuid()
            and stat.S_ISDIR(parent.st_mode)
            and parent.st_mode & 0o077 == 0
        )
    except OSError:
        return False


def _outside_repository(path: Path, repository_root: Path) -> bool:
    try:
        return not path.resolve(strict=True).is_relative_to(repository_root.resolve(strict=True))
    except OSError:
        return False


def load_private_holdout(
    suite_path: Path,
    attestation_path: Path,
    *,
    expected_attestation_sha256: str,
    repository_root: Path,
    reference_cases: tuple[AgentEvalCase, ...],
    allow_test_attestation: bool = False,
) -> PrivateHoldout:
    """Load a sealed corpus from an owner-only directory and verify its attestation.

    The expected attestation digest must be supplied out of band by the independent
    evaluator. Test fixtures can opt into the non-acceptance authority explicitly.
    """
    if re.fullmatch(r"[a-f0-9]{64}", expected_attestation_sha256) is None:
        raise HoldoutError("holdout_attestation_digest_required")
    if suite_path.resolve(strict=False) == attestation_path.resolve(strict=False):
        raise HoldoutError("holdout_artifact_paths_must_differ")
    if not _outside_repository(suite_path, repository_root) or not _outside_repository(
        attestation_path, repository_root
    ):
        raise HoldoutError("holdout_artifacts_must_be_outside_repository")
    if not _is_private_file(suite_path) or not _is_private_file(attestation_path):
        raise HoldoutError("holdout_artifacts_must_be_owner_only_files")

    try:
        if attestation_path.stat().st_size > 64_000:
            raise HoldoutError("holdout_attestation_too_large")
        raw_attestation = attestation_path.read_bytes()
        attestation_sha256 = sha256_bytes(raw_attestation)
        if attestation_sha256 != expected_attestation_sha256:
            raise HoldoutError("holdout_attestation_digest_mismatch")
        parsed_attestation = json.loads(
            raw_attestation,
            object_pairs_hook=_unique_object,
            parse_constant=_invalid_constant,
        )
        attestation = HoldoutAttestation.model_validate(parsed_attestation)
    except HoldoutError:
        raise
    except (OSError, UnicodeDecodeError, json.JSONDecodeError, ValidationError) as exc:
        raise HoldoutError("holdout_attestation_invalid") from exc

    try:
        document, cases, suite_sha256 = load_corpus_file(suite_path)
    except CorpusError as exc:
        raise HoldoutError("holdout_corpus_invalid") from exc
    if attestation.selection_authority != "independent_acceptance" and not allow_test_attestation:
        raise HoldoutError("holdout_selection_not_independent")
    if document["suite_version"] != attestation.suite_version:
        raise HoldoutError("holdout_suite_version_mismatch")
    if suite_sha256 != attestation.suite_sha256:
        raise HoldoutError("holdout_suite_digest_mismatch")
    reference_by_id = {case.case_id: case for case in reference_cases}
    if frozenset(case.case_id for case in cases) != frozenset(reference_by_id):
        raise HoldoutError("holdout_case_matrix_mismatch")
    execution_fields = (
        "intent",
        "expected_behavior",
        "expected_error_category",
        "expected_route",
        "persistence_required",
        "expected_facts",
        "expected_absent_signals",
        "allowed_tools",
        "required_tools",
        "forbidden_tools",
        "source_surface",
        "vehicle_fixture",
        "session_fixture",
        "source_role",
        "forbidden_claims",
    )
    for case in cases:
        reference = reference_by_id[case.case_id]
        if any(getattr(case, name) != getattr(reference, name) for name in execution_fields):
            raise HoldoutError("holdout_execution_contract_mismatch")
        if case.question == reference.question:
            raise HoldoutError("holdout_question_duplicates_open_case")
    selected_at = attestation.selected_at.astimezone(UTC)
    if selected_at > datetime.now(UTC):
        raise HoldoutError("holdout_selection_timestamp_in_future")
    return PrivateHoldout(
        document=document,
        cases=cases,
        suite_sha256=suite_sha256,
        attestation=attestation,
        attestation_sha256=attestation_sha256,
    )
