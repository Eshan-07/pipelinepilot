from pathlib import Path

import pytest

from app.classifier import classify

LOG_DIR = Path(__file__).resolve().parents[2] / "failures" / "logs"


@pytest.mark.parametrize(
    "folder,expected",
    [
        ("bad-dependency", "dependency_conflict"),
        ("broken-dockerfile", "docker_build_error"),
        ("failing-test", "test_failure"),
        ("missing-env", "config_error"),
    ],
)
def test_real_saved_logs(folder, expected):
    text = (LOG_DIR / folder / "run.log").read_text(errors="replace")
    assert classify(text).label == expected


def test_pip_with_no_versions_is_a_network_problem():
    log = (
        "ERROR: Could not find a version that satisfies the requirement "
        "fastapi==0.115.6 (from versions: none)\n"
        "ERROR: No matching distribution found for fastapi==0.115.6"
    )
    r = classify(log)
    assert r.label == "network_error"
    assert r.rule == "pip-no-versions"


def test_out_of_disk_is_a_runner_problem():
    assert classify("write error: No space left on device").label == "runner_resource"


def test_unknown_when_nothing_matches():
    r = classify("everything looks fine here")
    assert (r.label, r.rule, r.evidence) == ("unknown", None, None)


def test_empty_log_is_unknown():
    assert classify("").label == "unknown"


def test_evidence_has_no_timestamp():
    r = classify("2026-12-02T18:11:44.85Z ERROR: No matching distribution found for x==9")
    assert r.evidence == "ERROR: No matching distribution found for x==9"


def test_failed_test_with_network_warning_stays_a_test_failure():
    log = (
        "FAILED tests/test_x.py::test_retry - AssertionError: assert 3 == 4\n"
        "WARNING Retrying after Temporary failure in name resolution"
    )
    assert classify(log).label == "test_failure"


def test_disk_full_during_docker_build_is_a_runner_problem():
    log = "ERROR: failed to solve: failed to copy: write /var/lib/docker/x: no space left on device"
    assert classify(log).label == "runner_resource"


def test_permission_denied_is_a_config_problem():
    assert classify("bash: ./deploy.sh: Permission denied").label == "config_error"


def test_evidence_prefers_the_assertion_line_over_the_banner():
    log = "=== FAILURES ===\nE   AssertionError: assert 1 == 2"
    r = classify(log)
    assert r.label == "test_failure"
    assert "AssertionError" in r.evidence


def test_rule_accuracy_on_synthetic_dataset_stays_high():
    import json

    data = Path(__file__).resolve().parents[1] / "data" / "labelled_logs.jsonl"
    rows = [json.loads(line) for line in data.read_text().splitlines() if line.strip()]
    correct = sum(classify(r["log_text"]).label == r["label"] for r in rows)
    assert correct / len(rows) >= 0.95
