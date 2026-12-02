# Failure scenarios

Each scenario is a branch named `fail/<name>`. `main` stays green.

| # | Branch | Category | What breaks |
|---|--------|----------|-------------|
| 1 | fail/bad-dependency | dependency conflict | pinned package version does not exist |
| 2 | fail/broken-dockerfile | docker build error | bad Dockerfile instruction |
| 3 | fail/failing-test | test failure | assertion fails after a code change |
| 4 | fail/missing-env | config/permission | app needs an env var that is not set |

## Rules
- Never merge a `fail/*` branch into main.
- Logs go in `failures/logs/<name>/` (raw, unedited).
