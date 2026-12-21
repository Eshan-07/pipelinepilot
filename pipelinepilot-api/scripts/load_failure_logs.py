"""Load the saved Phase 3 failure logs into PipelinePilot via POST /runs."""
import os
import subprocess
import sys
from pathlib import Path

import httpx

API = "http://127.0.0.1:8001"
REPO = "Eshan-07/pipelinepilot"
LOG_DIR = Path(__file__).resolve().parents[2] / "failures" / "logs"

# scenario folder -> (failed step name, workflow job)
SCENARIOS = {
    "bad-dependency": "Install dependencies",
    "broken-dockerfile": "Build image",
    "failing-test": "Run tests",
    "missing-env": "Smoke test (run container and hit /health)",
}


def branch_sha(branch: str) -> str:
    out = subprocess.run(
        ["git", "rev-parse", "--short=7", f"origin/{branch}"],
        capture_output=True, text=True,
    )
    return out.stdout.strip() or "0000000"


def main() -> int:
    for name, step in SCENARIOS.items():
        log_file = LOG_DIR / name / "run.log"
        if not log_file.exists():
            print(f"SKIP {name}: {log_file} not found")
            continue
        branch = f"fail/{name}"
        payload = {
            "repo": REPO,
            "branch": branch,
            "commit_sha": branch_sha(branch),
            "workflow_name": "CI",
            "status": "failure",
            "failed_step": step,
            "log_text": log_file.read_text(errors="replace"),
        }
        r = httpx.post(f"{API}/runs", json=payload, timeout=30, headers={"X-API-Key": os.environ.get("API_KEY", "")})
        print(f"{name}: HTTP {r.status_code} -> id {r.json().get('id')}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
