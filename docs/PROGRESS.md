# Progress

- **Current version:** 0.0.1 (unreleased)
- **Current phase:** none active — Phase 04 completed; Phase 05 not started (awaiting maintainer go-ahead)
- **Current step:** —
- **Last updated:** 2026-12-12

## Completed phases

- Phase 00 — Project Initialization (approved 2026-12-12; CI verification deferred, KI-004)
- Phase 01 — Image Acquisition (approved 2026-12-12; camera path untested, KI-006)
- Phase 02 — Image Preprocessing (approved 2026-12-12)
- Phase 03 — Thresholding and Segmentation (approved 2026-12-12; synthetic evaluation only, KI-008/KI-009)
- Phase 04 — Object Detection and Contour Analysis (approved 2026-12-12; touching objects merge, KI-010)

## Completed tasks (Phase 00)

T-000 … T-008: environment inspected, Python 3.12 venv, `pyproject.toml` + `src/visionqc`
skeleton, dev tools, `.gitignore`/`.gitattributes`, root and `docs/` documentation,
pre-commit with Gitleaks, CI security workflow, Dependabot. Details in [TASKS.md](TASKS.md).

## Active tasks

None.

## Pending tasks

- T-012 — enable GitHub security settings (maintainer, optional)
- T-013 — re-enable CI after billing fix (on request)

## Blockers

- CI cannot run until the GitHub account billing issue is resolved (KI-004). The `security`
  workflow is disabled on GitHub until the maintainer asks to re-enable it; local pre-commit checks still run.

## Latest verified test results

Run locally on 2026-12-12, Windows 11, Python 3.12.10, OpenCV 5.1.0, NumPy 2.5.5:

| Check | Result |
|-------|--------|
| `pytest` | 121 passed (16 acquisition/package + 48 preprocessing + 29 segmentation + 28 detection) |
| `ruff check .` / `ruff format --check .` | All checks passed; 31 files formatted |
| `pre-commit run --all-files` | All 10 hooks passed (incl. Gitleaks) |
| `pip-audit --skip-editable` | No known vulnerabilities found |
| `python examples/detection_demo.py --scenes 20` | Exact object count 20/20 scenes, exact hole count 20/20; raw Otsu without filtering 0/20; touching discs 3 → 2 ([algorithms/detection.md](algorithms/detection.md)) |
| `python examples/segmentation_demo.py` | Runs; IoU table in [algorithms/segmentation.md](algorithms/segmentation.md) |
| acquisition / preprocessing demos | Run (unchanged) |
| GitHub Actions | Not executed (KI-004) |

## Next recommended action

Wait for the maintainer to request Phase 05 (Geometric Analysis and Measurement). Do not start
it unprompted.
