import re
from dataclasses import dataclass

TIMESTAMP = re.compile(r"^\d{4}-\d{2}-\d{2}T[\d:.]+Z\s?")


@dataclass(frozen=True)
class Rule:
    label: str
    name: str
    pattern: re.Pattern


def _rule(label: str, name: str, regex: str) -> Rule:
    return Rule(label, name, re.compile(regex, re.MULTILINE))


# Order matters: the first rule that matches wins.
# 1. A clue that settles the cause by itself (pip saw no versions at all = network).
# 2. Runner problems, because a full disk or no memory causes other errors too.
# 3. Root-cause clues: dependency, docker, config.
# 4. "Tests ran and failed", before the generic network clues, because captured
#    test output can contain network warnings that are not the cause.
# 5. Generic network clues last.
RULES = [
    _rule("network_error", "pip-no-versions",
          r"\(from versions: none\)"),
    _rule("runner_resource", "out-of-disk-or-memory",
          r"(?i:No space left on device)|OOMKilled|exit code 137|Cannot allocate memory|\bMemoryError\b"),
    _rule("dependency_conflict", "pip-resolution",
          r"No matching distribution found|Could not find a version that satisfies|ResolutionImpossible"),
    _rule("dependency_conflict", "npm-resolution",
          r"npm ERR! (code (ETARGET|ERESOLVE)|notarget)"),
    _rule("docker_build_error", "docker-build",
          r"failed to solve|failed to compute cache key|dockerfile parse error|returned a non-zero code|Unable to locate package"),
    _rule("config_error", "env-var-not-set",
          r"FATAL: .*environment variable .* (is )?not set|KeyError: '[A-Z_]+'|Input required and not supplied"),
    _rule("config_error", "permission-denied",
          r"Permission denied"),
    _rule("test_failure", "pytest-assertion",
          r"^(\S+\s)?E\s+AssertionError|^(\S+\s)?FAILED tests/"),
    _rule("test_failure", "pytest-banner-or-summary",
          r"={3,} FAILURES ={3,}|={3,} \d+ failed"),
    _rule("test_failure", "jest-summary",
          r"Tests:\s+\d+ failed"),
    _rule("network_error", "network-failure",
          r"Temporary failure in name resolution|Connection timed out|ReadTimeoutError|Max retries exceeded|Could not resolve host"),
]


@dataclass(frozen=True)
class Result:
    label: str
    rule: str | None
    evidence: str | None


def _line_at(text: str, pos: int) -> str:
    start = text.rfind("\n", 0, pos) + 1
    end = text.find("\n", pos)
    line = text[start : end if end != -1 else len(text)]
    return TIMESTAMP.sub("", line).strip()[:200]


def classify(log_text: str) -> Result:
    for rule in RULES:
        m = rule.pattern.search(log_text)
        if m:
            return Result(rule.label, rule.name, _line_at(log_text, m.start()))
    return Result("unknown", None, None)
