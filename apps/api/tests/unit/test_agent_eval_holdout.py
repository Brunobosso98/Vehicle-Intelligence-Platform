import hashlib
import json
import subprocess
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pytest

from vehicle_platform.agent_evaluation import cli
from vehicle_platform.agent_evaluation.cli import DEFAULT_SUITE, _private_holdout_summary
from vehicle_platform.agent_evaluation.contracts import AgentEvalCase
from vehicle_platform.agent_evaluation.corpus import canonical_json, load_corpus, sha256_bytes
from vehicle_platform.agent_evaluation.holdout import HoldoutError, load_private_holdout

SuiteMutation = Callable[[dict[str, Any]], None]


def _write_owner_only(path: Path, content: bytes) -> None:
    path.write_bytes(content)
    path.chmod(0o600)


def _rewrite_attestation(path: Path, attestation: dict[str, object]) -> str:
    raw = json.dumps(attestation, sort_keys=True).encode()
    _write_owner_only(path, raw)
    return hashlib.sha256(raw).hexdigest()


def _rewrite_private_pair(
    suite_path: Path,
    attestation_path: Path,
    mutate_suite: SuiteMutation | None = None,
    mutate_attestation: SuiteMutation | None = None,
) -> str:
    document = json.loads(suite_path.read_text())
    if mutate_suite is not None:
        mutate_suite(document)
    suite_sha256 = sha256_bytes(canonical_json(document))
    _write_owner_only(suite_path, json.dumps(document).encode())
    attestation = json.loads(attestation_path.read_text())
    attestation["suite_version"] = document["suite_version"]
    attestation["suite_sha256"] = suite_sha256
    if mutate_attestation is not None:
        mutate_attestation(attestation)
    return _rewrite_attestation(attestation_path, attestation)


def _private_fixture(
    tmp_path: Path,
) -> tuple[Path, Path, str, tuple[AgentEvalCase, ...]]:
    private_dir = tmp_path / "phase11-private-test"
    private_dir.mkdir(mode=0o700)
    private_dir.chmod(0o700)
    suite_path = private_dir / "suite.json"
    public_document, reference_cases, _public_sha256 = load_corpus(DEFAULT_SUITE)
    document = json.loads(json.dumps(public_document))
    document["suite_version"] = "phase11-test-holdout-v1"
    document["author"] = "unit test fixture"
    for case in document["cases"]:
        case["question"] = f"Unit test: {case['question']}"[:2000]
    suite_sha256 = sha256_bytes(canonical_json(document))
    _write_owner_only(suite_path, json.dumps(document).encode())
    attestation = {
        "schema_version": "phase11-holdout-attestation/1",
        "holdout_version": "phase11-test-holdout-v1",
        "selection_authority": "test_only",
        "selection_method": "Unit test input only; no independent selection occurred.",
        "selected_by": "unit test fixture",
        "selected_at": datetime.now(UTC).isoformat(),
        "suite_version": document["suite_version"],
        "suite_sha256": suite_sha256,
    }
    raw_attestation = json.dumps(attestation, sort_keys=True).encode()
    attestation_path = private_dir / "attestation.json"
    _write_owner_only(attestation_path, raw_attestation)
    return (
        suite_path,
        attestation_path,
        hashlib.sha256(raw_attestation).hexdigest(),
        reference_cases,
    )


def test_private_corpus_loader_checks_owner_only_external_fixture(tmp_path: Path) -> None:
    suite_path, attestation_path, attestation_sha, reference_cases = _private_fixture(tmp_path)

    loaded = load_private_holdout(
        suite_path,
        attestation_path,
        expected_attestation_sha256=attestation_sha,
        repository_root=Path(__file__).resolve().parents[4],
        reference_cases=reference_cases,
        allow_test_attestation=True,
    )

    assert len(loaded.cases) == 54
    assert loaded.suite_sha256 == loaded.attestation.suite_sha256
    assert loaded.attestation.selection_authority == "test_only"
    assert loaded.attestation_sha256 == attestation_sha


def test_private_corpus_loader_never_accepts_test_attestation_for_acceptance(
    tmp_path: Path,
) -> None:
    suite_path, attestation_path, attestation_sha, reference_cases = _private_fixture(tmp_path)

    with pytest.raises(HoldoutError, match="holdout_selection_not_independent"):
        load_private_holdout(
            suite_path,
            attestation_path,
            expected_attestation_sha256=attestation_sha,
            repository_root=Path(__file__).resolve().parents[4],
            reference_cases=reference_cases,
        )


def test_private_corpus_loader_rejects_attestation_tampering_without_echoing_input(
    tmp_path: Path,
) -> None:
    suite_path, attestation_path, _attestation_sha, reference_cases = _private_fixture(tmp_path)

    with pytest.raises(HoldoutError, match="holdout_attestation_digest_mismatch") as error:
        load_private_holdout(
            suite_path,
            attestation_path,
            expected_attestation_sha256="0" * 64,
            repository_root=Path(__file__).resolve().parents[4],
            reference_cases=reference_cases,
        )

    assert "question" not in str(error.value)
    assert "P11-" not in str(error.value)


def test_private_corpus_loader_rejects_repository_paths_and_public_permissions(
    tmp_path: Path,
) -> None:
    suite_path, attestation_path, attestation_sha, reference_cases = _private_fixture(tmp_path)
    repository_root = Path(__file__).resolve().parents[4]

    with pytest.raises(HoldoutError, match="holdout_artifacts_must_be_outside_repository"):
        load_private_holdout(
            Path(__file__).resolve(),
            attestation_path,
            expected_attestation_sha256=attestation_sha,
            repository_root=repository_root,
            reference_cases=reference_cases,
        )

    suite_path.chmod(0o644)
    with pytest.raises(HoldoutError, match="holdout_artifacts_must_be_owner_only_files"):
        load_private_holdout(
            suite_path,
            attestation_path,
            expected_attestation_sha256=attestation_sha,
            repository_root=repository_root,
            reference_cases=reference_cases,
            allow_test_attestation=True,
        )

    suite_path.chmod(0o600)
    suite_path.parent.chmod(0o755)
    with pytest.raises(HoldoutError, match="holdout_artifacts_must_be_owner_only_files"):
        load_private_holdout(
            suite_path,
            attestation_path,
            expected_attestation_sha256=attestation_sha,
            repository_root=repository_root,
            reference_cases=reference_cases,
            allow_test_attestation=True,
        )


def test_private_corpus_loader_rejects_missing_and_symlink_paths(tmp_path: Path) -> None:
    suite_path, attestation_path, attestation_sha, reference_cases = _private_fixture(tmp_path)
    root = Path(__file__).resolve().parents[4]

    with pytest.raises(HoldoutError, match="holdout_artifacts_must_be_outside_repository"):
        load_private_holdout(
            tmp_path / "missing-suite.json",
            attestation_path,
            expected_attestation_sha256=attestation_sha,
            repository_root=root,
            reference_cases=reference_cases,
        )

    link_path = suite_path.with_name("suite-link.json")
    link_path.symlink_to(suite_path)
    with pytest.raises(HoldoutError, match="holdout_artifacts_must_be_owner_only_files"):
        load_private_holdout(
            link_path,
            attestation_path,
            expected_attestation_sha256=attestation_sha,
            repository_root=root,
            reference_cases=reference_cases,
        )
    parent_link = tmp_path / "phase11-private-link"
    parent_link.symlink_to(suite_path.parent, target_is_directory=True)
    with pytest.raises(HoldoutError, match="holdout_artifacts_must_be_owner_only_files"):
        load_private_holdout(
            parent_link / suite_path.name,
            attestation_path,
            expected_attestation_sha256=attestation_sha,
            repository_root=root,
            reference_cases=reference_cases,
        )


def test_private_corpus_loader_rejects_bad_digest_and_duplicate_paths(tmp_path: Path) -> None:
    suite_path, attestation_path, attestation_sha, reference_cases = _private_fixture(tmp_path)
    root = Path(__file__).resolve().parents[4]

    with pytest.raises(HoldoutError, match="holdout_attestation_digest_required"):
        load_private_holdout(
            suite_path,
            attestation_path,
            expected_attestation_sha256="not-a-digest",
            repository_root=root,
            reference_cases=reference_cases,
        )

    with pytest.raises(HoldoutError, match="holdout_artifact_paths_must_differ"):
        load_private_holdout(
            suite_path,
            suite_path,
            expected_attestation_sha256=attestation_sha,
            repository_root=root,
            reference_cases=reference_cases,
        )


@pytest.mark.parametrize(
    "replacement",
    [datetime.now().isoformat(), "2026-12-15T12:00:00+01:00"],
)
def test_private_corpus_loader_rejects_non_utc_attestation_time(
    tmp_path: Path, replacement: str
) -> None:
    suite_path, attestation_path, _attestation_sha, reference_cases = _private_fixture(tmp_path)
    attestation = json.loads(attestation_path.read_text())
    attestation["selected_at"] = replacement
    attestation_sha = _rewrite_attestation(attestation_path, attestation)

    with pytest.raises(HoldoutError, match="holdout_attestation_invalid"):
        load_private_holdout(
            suite_path,
            attestation_path,
            expected_attestation_sha256=attestation_sha,
            repository_root=Path(__file__).resolve().parents[4],
            reference_cases=reference_cases,
            allow_test_attestation=True,
        )


def test_private_corpus_loader_rejects_authority_version_mismatch(tmp_path: Path) -> None:
    suite_path, attestation_path, _attestation_sha, reference_cases = _private_fixture(tmp_path)
    attestation = json.loads(attestation_path.read_text())
    attestation["holdout_version"] = "phase11-independent-holdout-v1"
    attestation_sha = _rewrite_attestation(attestation_path, attestation)

    with pytest.raises(HoldoutError, match="holdout_attestation_invalid"):
        load_private_holdout(
            suite_path,
            attestation_path,
            expected_attestation_sha256=attestation_sha,
            repository_root=Path(__file__).resolve().parents[4],
            reference_cases=reference_cases,
            allow_test_attestation=True,
        )


@pytest.mark.parametrize(
    ("raw", "reason"),
    [
        (
            b'{"schema_version":"phase11-holdout-attestation/1",'
            b'"schema_version":"phase11-holdout-attestation/1"}',
            "holdout_attestation_duplicate_key",
        ),
        (b'{"value":NaN}', "holdout_attestation_non_finite_number"),
    ],
)
def test_private_corpus_loader_rejects_ambiguous_or_non_finite_attestation_json(
    tmp_path: Path, raw: bytes, reason: str
) -> None:
    suite_path, attestation_path, _attestation_sha, reference_cases = _private_fixture(tmp_path)
    _write_owner_only(attestation_path, raw)

    with pytest.raises(HoldoutError, match=reason):
        load_private_holdout(
            suite_path,
            attestation_path,
            expected_attestation_sha256=hashlib.sha256(raw).hexdigest(),
            repository_root=Path(__file__).resolve().parents[4],
            reference_cases=reference_cases,
            allow_test_attestation=True,
        )


def test_private_corpus_loader_rejects_oversized_attestation(tmp_path: Path) -> None:
    suite_path, attestation_path, _attestation_sha, reference_cases = _private_fixture(tmp_path)
    raw = b" " * 64_001
    _write_owner_only(attestation_path, raw)

    with pytest.raises(HoldoutError, match="holdout_attestation_too_large"):
        load_private_holdout(
            suite_path,
            attestation_path,
            expected_attestation_sha256=hashlib.sha256(raw).hexdigest(),
            repository_root=Path(__file__).resolve().parents[4],
            reference_cases=reference_cases,
            allow_test_attestation=True,
        )


def test_private_corpus_loader_rejects_invalid_corpus_document(tmp_path: Path) -> None:
    suite_path, attestation_path, attestation_sha, reference_cases = _private_fixture(tmp_path)
    _write_owner_only(suite_path, b"{}")

    with pytest.raises(HoldoutError, match="holdout_corpus_invalid"):
        load_private_holdout(
            suite_path,
            attestation_path,
            expected_attestation_sha256=attestation_sha,
            repository_root=Path(__file__).resolve().parents[4],
            reference_cases=reference_cases,
            allow_test_attestation=True,
        )


@pytest.mark.parametrize(
    ("mutate_suite", "mutate_attestation", "reason"),
    [
        (
            lambda document: document["cases"].pop(),
            None,
            "holdout_case_matrix_mismatch",
        ),
        (
            lambda document: document["cases"][0].update(required_tools=[]),
            None,
            "holdout_execution_contract_mismatch",
        ),
        (
            lambda document: document["cases"][0].update(
                question=load_corpus(DEFAULT_SUITE)[1][0].question
            ),
            None,
            "holdout_question_duplicates_open_case",
        ),
        (
            None,
            lambda attestation: attestation.update(suite_version="phase11-test-holdout-v2"),
            "holdout_suite_version_mismatch",
        ),
        (
            None,
            lambda attestation: attestation.update(suite_sha256="0" * 64),
            "holdout_suite_digest_mismatch",
        ),
        (
            None,
            lambda attestation: attestation.update(selected_at="2999-01-01T00:00:00Z"),
            "holdout_selection_timestamp_in_future",
        ),
    ],
)
def test_private_corpus_loader_rejects_inconsistent_holdout_contracts(
    tmp_path: Path,
    mutate_suite: SuiteMutation | None,
    mutate_attestation: SuiteMutation | None,
    reason: str,
) -> None:
    suite_path, attestation_path, _attestation_sha, reference_cases = _private_fixture(tmp_path)
    attestation_sha = _rewrite_private_pair(
        suite_path,
        attestation_path,
        mutate_suite,
        mutate_attestation,
    )

    with pytest.raises(HoldoutError, match=reason):
        load_private_holdout(
            suite_path,
            attestation_path,
            expected_attestation_sha256=attestation_sha,
            repository_root=Path(__file__).resolve().parents[4],
            reference_cases=reference_cases,
            allow_test_attestation=True,
        )


def test_private_holdout_terminal_summary_excludes_case_content() -> None:
    public = _private_holdout_summary(
        {
            "status": "PASS",
            "evaluation_scope": "independent_holdout",
            "cases_total": 54,
            "cases_passed": 54,
            "cases": [{"case_id": "private-case-id", "question": "private prompt"}],
        },
        attestation_sha256="a" * 64,
    )

    serialized = json.dumps(public)
    assert "private-case-id" not in serialized
    assert "private prompt" not in serialized
    assert public["status"] == "PASS"
    assert public["cases_passed"] == 54


@pytest.mark.parametrize(
    ("returncode", "runner_report", "expected_status", "expected_returncode"),
    [
        (
            0,
            {
                "status": "PASS",
                "evaluation_scope": "independent_holdout",
                "independent_holdout_status": "PASS",
                "cases_total": 54,
                "cases_passed": 54,
                "cases": [{"case_id": "private-case-id", "question": "private prompt"}],
            },
            "PASS",
            0,
        ),
        (
            1,
            {"status": "RUNNING", "evaluation_scope": "independent_holdout"},
            "INCOMPLETE",
            1,
        ),
        (1, ["invalid report shape"], "INCOMPLETE", 1),
        (
            2,
            {
                "status": "FAIL",
                "evaluation_scope": "independent_holdout",
                "independent_holdout_status": "FAIL",
            },
            "FAIL",
            2,
        ),
    ],
)
def test_private_run_cli_redacts_results_and_normalizes_failures(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    returncode: int,
    runner_report: object,
    expected_status: str,
    expected_returncode: int,
) -> None:
    suite_path, attestation_path, attestation_sha, reference_cases = _private_fixture(tmp_path)
    holdout = load_private_holdout(
        suite_path,
        attestation_path,
        expected_attestation_sha256=attestation_sha,
        repository_root=Path(__file__).resolve().parents[4],
        reference_cases=reference_cases,
        allow_test_attestation=True,
    )
    monkeypatch.setattr(cli, "ROOT", tmp_path)
    monkeypatch.setattr(cli, "GIT", None)
    monkeypatch.setattr(cli, "load_private_holdout", lambda *_args, **_kwargs: holdout)
    monkeypatch.setenv("ENVIRONMENT", "test")
    monkeypatch.setenv(
        "TEST_DATABASE_URL",
        "postgresql+asyncpg://vehicle:test-only@127.0.0.1:5432/vehicle_test",
    )

    def fake_run(command: list[str], **_kwargs: object) -> Any:
        report_path = tmp_path / ".validation/phase11/holdout/sanitized-report.json"
        if isinstance(runner_report, bytes):
            report_path.write_bytes(runner_report)
        else:
            report_path.write_text(json.dumps(runner_report))
        return subprocess.CompletedProcess(command, returncode)

    monkeypatch.setattr(cli.subprocess, "run", fake_run)
    result = cli.main(
        [
            "run",
            "--independent-holdout",
            "--suite",
            str(suite_path),
            "--holdout-attestation",
            str(attestation_path),
            "--attestation-sha256",
            attestation_sha,
        ]
    )

    output = capsys.readouterr().out
    assert result == expected_returncode
    assert json.loads(output)["status"] == expected_status
    assert "private-case-id" not in output
    assert "private prompt" not in output
