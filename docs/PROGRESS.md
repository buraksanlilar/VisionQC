# Progress

- **Current version:** 0.0.1 (unreleased)
- **Current phase:** none active — Phase 01 completed; Phase 02 not started (awaiting maintainer go-ahead)
- **Current step:** —
- **Last updated:** 2026-12-12

## Completed phases

- Phase 00 — Project Initialization (approved 2026-12-12; CI verification deferred, KI-004)
- Phase 01 — Image Acquisition (approved 2026-12-12; camera path untested, KI-006)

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

Run locally on 2026-12-12, Windows 11, Python 3.12.10, OpenCV 5.1.0, NumPy 2.5.5 (staged, not committed):

| Check | Result |
|-------|--------|
| `pytest` | 16 passed |
| `ruff check .` / `ruff format --check .` | All checks passed; 22 files formatted |
| `pre-commit run --all-files` | All 10 hooks passed |
| `pip-audit --skip-editable` | No known vulnerabilities found |
| `python examples/acquisition_demo.py` | 3 images loaded, corrupted file skipped, 20/20 video frames read |
| GitHub Actions | Not executed (KI-004) |

## Next recommended action

Wait for the maintainer to request Phase 02 (Image Preprocessing). Do not start it unprompted. See [SESSION_HANDOFF.md](SESSION_HANDOFF.md).
