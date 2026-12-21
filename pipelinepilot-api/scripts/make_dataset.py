"""Build a labelled dataset of synthetic CI failure logs: python -m scripts.make_dataset"""
import json
import random
from collections import Counter
from pathlib import Path

random.seed(42)
OUT = Path(__file__).resolve().parents[1] / "data" / "labelled_logs.jsonl"
PER_KIND = 6

PKGS = ["fastapi", "uvicorn", "requests", "numpy", "pandas", "flask", "django",
        "pydantic", "sqlalchemy", "httpx", "boto3", "celery", "redis", "gunicorn"]
VERS = ["0.999.0", "99.0.0", "12.4.1", "3.14.0", "7.7.7", "2.99.1"]
FOLDERS = ["application", "src", "backend", "service", "code", "web"]
ENVVARS = ["DATABASE_URL", "SECRET_KEY", "API_TOKEN", "REDIS_URL", "AWS_REGION", "SMTP_HOST"]
FUNCS = ["add", "multiply", "login", "parse_date", "get_user", "total_price", "slugify"]
HOSTS = ["pypi.org", "files.pythonhosted.org", "registry-1.docker.io", "github.com", "deb.debian.org"]
NOISE = [
    "##[group]Run actions/checkout@v4",
    "Syncing repository: Eshan-07/pipelinepilot",
    "##[group]Run actions/setup-python@v5",
    "Successfully set up CPython (3.12.16)",
    "Collecting anyio<5,>=3.4.0",
    "Using cached idna-3.22-py3-none-any.whl (70 kB)",
    "Downloading starlette-0.41.3-py3-none-any.whl (73 kB)",
    "Post job cleanup.",
    "DeprecationWarning: The anyio.abc.BlockingPortal alias is deprecated",
]
EXIT_CODES = {"res_137": 137}
TEMPLATES = {}


def template(kind, label):
    def deco(fn):
        TEMPLATES[kind] = (label, fn)
        return fn
    return deco


def rid(n=12):
    return "".join(random.choices("abcdefghijklmnopqrstuvwxyz0123456789", k=n))


def stamp():
    return (f"2026-12-{random.randint(1, 20):02d}T{random.randint(0, 23):02d}:"
            f"{random.randint(0, 59):02d}:{random.randint(0, 59):02d}."
            f"{random.randint(0, 9999999):07d}Z")


def wrap(core, code=1):
    lines = random.sample(NOISE, k=random.randint(3, 6)) + core
    lines.append(f"##[error]Process completed with exit code {code}.")
    return "\n".join(f"{stamp()} {line}" for line in lines)


# ---- dependency_conflict ----
@template("dep_pip_pin", "dependency_conflict")
def _():
    a, v = random.choice(PKGS), random.choice(VERS)
    return [f"ERROR: Could not find a version that satisfies the requirement {a}=={v} (from versions: 0.1.0, 0.2.0, 1.0.0, 1.1.0)",
            f"ERROR: No matching distribution found for {a}=={v}"]


@template("dep_pip_only", "dependency_conflict")
def _():
    return [f"ERROR: No matching distribution found for {random.choice(PKGS)}=={random.choice(VERS)}"]


@template("dep_resolution", "dependency_conflict")
def _():
    a = random.choice(PKGS)
    b = random.choice([x for x in PKGS if x != a])
    return [f"ERROR: Cannot install {a} and {b} because these package versions have conflicting dependencies.",
            "ERROR: ResolutionImpossible: for help visit https://pip.pypa.io/en/latest/topics/dependency-resolution/"]


@template("dep_npm", "dependency_conflict")
def _():
    return ["npm ERR! code ETARGET",
            f"npm ERR! notarget No matching version found for {random.choice(PKGS)}@{random.choice(VERS)}."]


# ---- network_error ----
@template("net_nover", "network_error")
def _():
    a, v = random.choice(PKGS), random.choice(["0.115.6", "8.3.4", "2.0.36"])
    return [f"ERROR: Could not find a version that satisfies the requirement {a}=={v} (from versions: none)",
            f"ERROR: No matching distribution found for {a}=={v}"]


@template("net_dns", "network_error")
def _():
    return ["WARNING: Retrying (Retry(total=4)) after connection broken by "
            f"'NewConnectionError: [Errno -3] Temporary failure in name resolution': /simple/{random.choice(PKGS)}/"]


@template("net_readtimeout", "network_error")
def _():
    return [f"pip._vendor.urllib3.exceptions.ReadTimeoutError: HTTPSConnectionPool(host='{random.choice(HOSTS)}', port=443): Read timed out."]


@template("net_curl_timeout", "network_error")
def _():
    return [f"curl: (28) Connection timed out after {random.choice([10003, 30001, 60002])} milliseconds"]


@template("net_maxretries", "network_error")
def _():
    return [f"requests.exceptions.ConnectionError: HTTPSConnectionPool(host='{random.choice(HOSTS)}', port=443): Max retries exceeded with url: /v2/"]


@template("net_resolve_host", "network_error")
def _():
    return [f"curl: (6) Could not resolve host: {random.choice(HOSTS)}"]


# ---- runner_resource ----
@template("res_disk", "runner_resource")
def _():
    return [f"tar: {rid(6)}.tar: Cannot write: No space left on device"]


@template("res_137", "runner_resource")
def _():
    return [f"/home/runner/work/_temp/{rid(8)}.sh: line 1: {random.randint(1000, 9999)} Killed python train.py"]


@template("res_oom", "runner_resource")
def _():
    return [f"container {rid()} exited with OOMKilled=true"]


@template("res_docker_disk", "runner_resource")
def _():
    return [f"ERROR: failed to solve: failed to copy: write /var/lib/docker/overlay2/{rid()}/diff/usr/lib/libx.so: no space left on device"]


@template("res_memoryerror", "runner_resource")
def _():
    return ["Traceback (most recent call last):",
            '  File "train.py", line 12, in <module>', "MemoryError"]


# ---- docker_build_error ----
@template("dk_copy", "docker_build_error")
def _():
    return [f'ERROR: failed to build: failed to solve: failed to compute cache key: failed to calculate checksum of ref {rid(26)}::{rid(25)}: "/{random.choice(FOLDERS)}": not found']


@template("dk_parse", "docker_build_error")
def _():
    return [f"ERROR: failed to solve: dockerfile parse error on line {random.randint(2, 20)}: unknown instruction: {random.choice(['COPPY', 'RUNN', 'FORM', 'EXPOSEE'])}"]


@template("dk_base", "docker_build_error")
def _():
    tag = random.choice(["3.99", "4.1", "2.0"])
    return [f"ERROR: failed to solve: python:{tag}-slim: failed to resolve source metadata for docker.io/library/python:{tag}-slim: not found"]


@template("dk_apt", "docker_build_error")
def _():
    return [f"The command '/bin/sh -c apt-get install -y {random.choice(PKGS)}' returned a non-zero code: 100"]


@template("dk_locate", "docker_build_error")
def _():
    return [f"E: Unable to locate package {random.choice(PKGS)}"]


# ---- config_error ----
@template("cfg_fatal", "config_error")
def _():
    return [f"FATAL: required environment variable {random.choice(ENVVARS)} is not set"]


@template("cfg_keyerror", "config_error")
def _():
    e = random.choice(ENVVARS)
    return ["Traceback (most recent call last):",
            '  File "app/settings.py", line 7, in <module>',
            f'    key = os.environ["{e}"]', f"KeyError: '{e}'"]


@template("cfg_input", "config_error")
def _():
    return [f"Error: Input required and not supplied: {random.choice(['token', 'path', 'registry'])}"]


@template("cfg_perm", "config_error")
def _():
    return [f"bash: ./{random.choice(['deploy.sh', 'build.sh', 'entrypoint.sh'])}: Permission denied"]


# ---- test_failure ----
@template("t_failed_line", "test_failure")
def _():
    f = random.choice(FUNCS)
    return [f"FAILED tests/test_{f}.py::test_{f} - AssertionError: assert {random.randint(-9, -1)} == {random.randint(1, 20)}"]


@template("t_assert", "test_failure")
def _():
    return [f"E       AssertionError: assert {{'result': {random.randint(-9, -1)}}} == {{'result': {random.randint(1, 20)}}}"]


@template("t_banner", "test_failure")
def _():
    f = random.choice(FUNCS)
    return ["=" * 35 + " FAILURES " + "=" * 35, f"{'_' * 30} test_{f} {'_' * 30}", "E   assert 1 == 2"]


@template("t_summary_only", "test_failure")
def _():
    return [f"=== {random.randint(1, 3)} failed, {random.randint(2, 30)} passed in {random.random() * 5:.2f}s ==="]


@template("t_jest", "test_failure")
def _():
    n, m = random.randint(1, 3), random.randint(2, 30)
    return [f"Tests:       {n} failed, {m} passed, {n + m} total"]


@template("t_mixed_network", "test_failure")
def _():
    f = random.choice(FUNCS)
    return [f"FAILED tests/test_{f}.py::test_retry_logic - AssertionError: assert 3 == 4",
            "---- Captured log call ----",
            "WARNING  urllib3.connectionpool:connectionpool.py:870 Retrying after Temporary failure in name resolution"]


# ---- unknown (out of scope) ----
@template("u_cancel", "unknown")
def _():
    return ["Error: The operation was canceled."]


@template("u_exit_only", "unknown")
def _():
    return []


def main():
    rows = []
    for kind, (label, fn) in TEMPLATES.items():
        for _ in range(PER_KIND):
            rows.append({"id": len(rows) + 1, "kind": kind, "label": label,
                         "log_text": wrap(fn(), EXIT_CODES.get(kind, 1))})
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w") as f:
        for r in rows:
            f.write(json.dumps(r) + "\n")
    print(f"wrote {len(rows)} rows to {OUT.name}")
    for label, n in sorted(Counter(r["label"] for r in rows).items()):
        print(f"  {label:22}{n}")


if __name__ == "__main__":
    main()
