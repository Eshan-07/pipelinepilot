# PipelinePilot

![CI](https://github.com/Eshan-07/pipelinepilot/actions/workflows/ci.yml/badge.svg)

An AI-powered helper for CI/CD pipelines. When a GitHub Actions run fails, PipelinePilot reads the logs, classifies the failure, explains the likely cause, suggests a fix, and validates it on a separate branch. A human always reviews and approves.

**Status:** Phase 2 complete (sample app, Dockerfile, CI pipeline). Work in progress.

## Repo layout
- `sample-app/` - small FastAPI app used as the "patient" we build and break on purpose
- `.github/workflows/` - CI pipeline
