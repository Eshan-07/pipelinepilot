import json
from pathlib import Path

DATA = Path(__file__).resolve().parents[1] / "data" / "labelled_logs.jsonl"
LABELS = {"dependency_conflict", "network_error", "runner_resource",
          "docker_build_error", "config_error", "test_failure", "unknown"}


def test_dataset_is_well_formed():
    rows = [json.loads(line) for line in DATA.read_text().splitlines() if line.strip()]
    assert len(rows) >= 150
    assert {r["label"] for r in rows} == LABELS
    assert all(r["log_text"] for r in rows)
