# Progress

- **Current version:** 0.0.1 (unreleased)
- **Current phase:** Phase 02 — Image Preprocessing · `AWAITING_APPROVAL`
- **Current step:** approval gate (implementation, tests and docs done)
- **Last updated:** 2026-12-12

## Completed phases

- Phase 00 — Project Initialization (approved 2026-12-12; CI verification deferred, KI-004)
- Phase 01 — Image Acquisition (approved 2026-12-12; camera path untested, KI-006)

## Completed tasks (Phase 00)

T-000 … T-008: environment inspected, Python 3.12 venv, `pyproject.toml` + `src/visionqc`
skeleton, dev tools, `.gitignore`/`.gitattributes`, root and `docs/` documentation,
pre-commit with Gitleaks, CI security workflow, Dependabot. Details in [TASKS.md](TASKS.md).

## Active tasks

T-0201 … T-0204 (Phase 02) done, awaiting maintainer review. See [TASKS.md](TASKS.md).

## Pending tasks

- T-012 — enable GitHub security settings (maintainer, optional)
- T-013 — re-enable CI after billing fix (on request)

Exercises and knowledge checks are given only on the maintainer's request (T-009/T-010 deferred).

## Blockers

- CI cannot run until the GitHub account billing issue is resolved (KI-004). The `security`
  workflow is disabled on GitHub until the maintainer asks to re-enable it; local pre-commit checks still run.

## Latest verified test results

Run locally on 2026-12-12, Windows 11, Python 3.12.10, OpenCV 5.1.0, NumPy 2.5.5 (not committed):

| Check | Result |
|-------|--------|
| `pytest` | 64 passed (16 acquisition/package + 48 preprocessing) |
| `ruff check .` / `ruff format --check .` | All checks passed; 25 files formatted |
| `pre-commit run --all-files` | All 10 hooks passed (incl. Gitleaks) |
| `pip-audit --skip-editable` | No known vulnerabilities found |
| `python examples/preprocessing_demo.py` | Runs; PSNR vs clean on the synthetic image: input 21.08, Gaussian k5 31.90, median k3 33.74, bilateral 33.30, NL-means 22.16 dB; 2 comparison PNGs written |
| GitHub Actions | Not executed (KI-004) |

## Next recommended action

Maintainer reviews Phase 02 (`src/visionqc/preprocessing.py`, tests, demo). After approval:
mark Phase 02 `COMPLETED`, commit. Do not start Phase 03 without explicit approval.
