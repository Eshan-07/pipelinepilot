"""Hand-written held-out logs in styles the rules never saw: python -m scripts.make_holdout"""
import json
from collections import Counter
from pathlib import Path

OUT = Path(__file__).resolve().parents[1] / "data" / "holdout_logs.jsonl"
rows = []


def add(label, kind, *lines):
    rows.append({"id": len(rows) + 1, "kind": kind, "label": label,
                 "log_text": "\n".join(lines)})


# ---- dependency_conflict ----
add("dependency_conflict", "go_unknown_revision",
    "go: github.com/foo/bar@v9.9.9: reading github.com/foo/bar/go.mod at revision v9.9.9: unknown revision v9.9.9",
    "Error: Process completed with exit code 1.")
add("dependency_conflict", "maven_missing_artifact",
    "[ERROR] Failed to execute goal on project demo: Could not resolve dependencies for project com.example:demo:jar:1.0: Could not find artifact org.foo:bar:jar:9.9.9 in central (https://repo.maven.apache.org/maven2)")
add("dependency_conflict", "cargo_no_version",
    'error: failed to select a version for the requirement `serde = "^99.0"`',
    "candidate versions found which didn't match: 1.0.200, 1.0.199")
add("dependency_conflict", "npm_eresolve",
    "npm ERR! code ERESOLVE",
    "npm ERR! ERESOLVE unable to resolve dependency tree")
add("dependency_conflict", "pip_incompatible",
    "ERROR: pip's dependency resolver does not currently take into account all the packages that are installed.",
    "requests 2.31.0 requires urllib3<3,>=1.21.1, but you have urllib3 3.0.0 which is incompatible.")
add("dependency_conflict", "yarn_no_versions",
    "error Couldn't find any versions for \"left-pad\" that matches \"99.0.0\"")

# ---- network_error ----
add("network_error", "go_no_such_host",
    "dial tcp: lookup proxy.golang.org on 127.0.0.53:53: no such host")
add("network_error", "npm_econnreset",
    "npm ERR! code ECONNRESET",
    "npm ERR! network request to https://registry.npmjs.org/left-pad failed, reason: read ECONNRESET")
add("network_error", "curl_refused",
    "curl: (7) Failed to connect to registry.example.com port 443: Connection refused")
add("network_error", "git_unable_to_access",
    "fatal: unable to access 'https://github.com/x/y.git/': Could not resolve host: github.com")
add("network_error", "node_etimedout",
    "Error: connect ETIMEDOUT 104.16.0.35:443")
add("network_error", "pip_connect_timeout",
    "WARNING: Retrying (Retry(total=0, connect=None)) after connection broken by 'ConnectTimeoutError(<pip._vendor.urllib3.connection.HTTPSConnection object>, 'Connection to pypi.org timed out. (connect timeout=15)')'")

# ---- runner_resource ----
add("runner_resource", "dotnet_no_space",
    "System.IO.IOException: No space left on device : '/home/runner/work/_temp/_runner_file_commands/save_state_1a2b'")
add("runner_resource", "runner_shutdown",
    "The runner has received a shutdown signal. This can happen when the runner service is stopped, or a manually started runner is canceled.")
add("runner_resource", "java_heap",
    "Exception in thread \"main\" java.lang.OutOfMemoryError: Java heap space")
add("runner_resource", "node_heap",
    "FATAL ERROR: Reached heap limit Allocation failed - JavaScript heap out of memory")
add("runner_resource", "exit_137",
    "Error: Process completed with exit code 137.")
add("runner_resource", "apt_write_error",
    "E: Write error - write (28: No space left on device)")

# ---- docker_build_error ----
add("docker_build_error", "lstat_dockerfile",
    "unable to prepare context: unable to evaluate symlinks in Dockerfile path: lstat /home/runner/work/x/Dockerfile: no such file or directory")
add("docker_build_error", "pull_access_denied",
    "Error response from daemon: pull access denied for myorg/base, repository does not exist or may require 'docker login'")
add("docker_build_error", "copy_failed_legacy",
    "Step 5/9 : COPY . /app",
    "COPY failed: file not found in build context or excluded by .dockerignore: stat app: file does not exist")
add("docker_build_error", "buildkit_run_failed",
    '#12 ERROR: process "/bin/sh -c npm run build" did not complete successfully: exit code: 2',
    '------',
    'ERROR: failed to solve: process "/bin/sh -c npm run build" did not complete successfully: exit code: 2')
add("docker_build_error", "uppercase_repo",
    "docker: invalid reference format: repository name must be lowercase.")

# ---- config_error ----
add("config_error", "unresolved_action",
    "Error: Unable to resolve action `actions/checkout@v99`, unable to find version `v99`")
add("config_error", "invalid_workflow",
    "Invalid workflow file: .github/workflows/ci.yml#L12",
    "The workflow is not valid. .github/workflows/ci.yml (Line: 12, Col: 9): Unexpected value 'runs_on'")
add("config_error", "no_access_integration",
    "Error: Resource not accessible by integration")
add("config_error", "eacces_lowercase",
    "EACCES: permission denied, open '/github/workspace/package-lock.json'")
add("config_error", "missing_setting",
    "ValueError: Missing required setting: DATABASE_URL")
add("config_error", "mkdir_permission",
    "mkdir: cannot create directory '/opt/app': Permission denied")

# ---- test_failure ----
add("test_failure", "junit_maven",
    "[ERROR] Tests run: 12, Failures: 2, Errors: 0, Skipped: 0",
    "[ERROR] There are test failures.")
add("test_failure", "go_test",
    "--- FAIL: TestAdd (0.00s)",
    "    add_test.go:12: expected 5, got -1",
    "FAIL",
    "FAIL\texample.com/calc\t0.004s")
add("test_failure", "pytest_failed_line",
    "FAILED tests/test_api.py::test_create - assert 404 == 201")
add("test_failure", "unittest",
    "FAIL: test_add (tests.test_calc.TestCalc)",
    "AssertionError: -1 != 5",
    "Ran 3 tests in 0.002s")
add("test_failure", "jest",
    "  add > returns sum",
    "    expect(received).toBe(expected)",
    "    Expected: 5",
    "    Received: -1",
    "Tests:       1 failed, 4 passed, 5 total")
add("test_failure", "rspec",
    "Failure/Error: expect(add(2, 3)).to eq(5)",
    "1 example, 1 failure")

# ---- unknown ----
add("unknown", "canceled", "Error: The operation was canceled.")
add("unknown", "bare_exit", "##[error]Process completed with exit code 1.")
add("unknown", "superseded",
    "Error: Canceling since a higher priority waiting request for 'ci-refs/heads/main' exists")

OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text("".join(json.dumps(r) + "\n" for r in rows))
print(f"wrote {len(rows)} rows to {OUT.name}")
for label, n in sorted(Counter(r["label"] for r in rows).items()):
    print(f"  {label:22}{n}")
