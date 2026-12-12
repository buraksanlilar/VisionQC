# Progress

- **Current version:** 0.0.1 (unreleased)
- **Current phase:** none active — Phase 00 completed; Phase 01 not started (awaiting maintainer go-ahead)
- **Current step:** —
- **Last updated:** 2026-12-12

## Completed phases

- Phase 00 — Project Initialization (approved 2026-12-12; CI verification deferred, KI-004)

## Completed tasks (Phase 00)

T-000 … T-008: environment inspected, Python 3.12 venv, `pyproject.toml` + `src/visionqc`
skeleton, dev tools, `.gitignore`/`.gitattributes`, root and `docs/` documentation,
pre-commit with Gitleaks, CI security workflow, Dependabot. Details in [TASKS.md](TASKS.md).

## Active tasks

None.

## Pending tasks

- T-012 — enable GitHub security settings (maintainer, optional)
- T-013 — re-enable CI after billing fix (on request)

Exercises and knowledge checks are given only on the maintainer's request (T-009/T-010 deferred).

## Blockers

- CI cannot run until the GitHub account billing issue is resolved (KI-004). The `security`
  workflow is disabled on GitHub until the maintainer asks to re-enable it; local pre-commit checks still run.

## Latest verified test results

Run locally on 2026-12-12, Windows 11, Python 3.12.10, files staged (not committed):

| Check | Tool version | Result |
|-------|--------------|--------|
| `pytest` | pytest 9.2.0 | 1 passed |
| `ruff check .` / `ruff format --check .` | ruff 0.17.7 | All checks passed; 17 files formatted |
| `pre-commit run --all-files` | pre-commit 4.7.0, gitleaks 8.30.0 | All 10 hooks passed |
| `pip-audit --skip-editable` | pip-audit 2.10.1 | No known vulnerabilities found |
| GitHub Actions `security` workflow | — | **Not executed**: jobs not started, account billing lock (KI-004) |

## Next recommended action

Wait for the maintainer to request Phase 01 (Image Acquisition). Do not start it unprompted. See [SESSION_HANDOFF.md](SESSION_HANDOFF.md).
