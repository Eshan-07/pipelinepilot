# Manual diagnosis baseline

Time yourself from "opened the failed run" to "I know the root cause and the fix".
Do this honestly, without any AI help.

| Scenario | Root cause (my words) | Fix | Minutes to diagnose |
|----------|-----------------------|-----|---------------------|
| bad-dependency | fastapi==0.999.0 does not exist on PyPI, so pip install failed | Pin back to last working version 0.115.6 (I first guessed 0.1.x, which exists but is ancient) | 3 |
| broken-dockerfile | Dockerfile COPY pointed to folder "application" which does not exist, so docker build failed | Change it back to COPY app ./app (needed help reading the error) | 8 |
| failing-test | /add returned a - b instead of a + b, so test_add got -1 but expected 5 | Change a - b back to a + b in app/main.py (needed help reading the pytest log) | 8 |
| missing-env | Container requires DATABASE_URL but the smoke test never sets it, so it exited at startup | Pass it at runtime with docker run -e DATABASE_URL=... (real values in GitHub Secrets, never a committed .env). Unaided, found by reading for FATAL | 1 |
