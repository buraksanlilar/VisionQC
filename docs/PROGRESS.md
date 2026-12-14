# Progress

- **Current version:** 0.0.1 (unreleased)
- **Current phase:** Phase 09 next — maintainer approved running Phases 06–09 back to back
  (2026-12-14), one commit per phase, stopping before Phase 10
- **Current step:** —
- **Last updated:** 2026-12-14

## Completed phases

- Phase 00 — Project Initialization (approved 2026-12-12; CI verification deferred, KI-004)
- Phase 01 — Image Acquisition (approved 2026-12-12; camera path untested, KI-006)
- Phase 02 — Image Preprocessing (approved 2026-12-12)
- Phase 03 — Thresholding and Segmentation (approved 2026-12-12; synthetic evaluation only, KI-008/KI-009)
- Phase 04 — Object Detection and Contour Analysis (approved 2026-12-12; touching objects merge, KI-010)
- Phase 05 — Geometric Analysis and Measurement (approved 2026-12-12; pixel units, small-object bias KI-012)
- Phase 06 — Camera Geometry and Calibration (approved in advance 2026-12-14; synthetic views only, KI-013)
- Phase 07 — Template Matching (approved in advance 2026-12-14; fixed pose only, KI-016)
- Phase 08 — Feature Matching and Image Registration (approved in advance 2026-12-14; planar, synthetic, KI-018)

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

Run locally on 2026-12-14, Windows 11, Python 3.12.10, OpenCV 5.1.0, NumPy 2.5.5:

| Check | Result |
|-------|--------|
| `pytest` | 198 passed (16 acquisition/package + 48 preprocessing + 29 segmentation + 28 detection + 25 measurement/synthetic + 22 calibration + 18 matching + 12 registration) |
| `ruff check .` / `ruff format --check .` | All checks passed; 48 files formatted |
| `pre-commit run --all-files` | All 10 hooks passed (incl. Gitleaks) |
| `pip-audit --skip-editable` | No known vulnerabilities found |
| `python examples/registration_demo.py` | 30 random homographies: SIFT 30/30 accurate (median 0.203 px, max 0.513), ORB 24 accurate / 6 coarse (max 4.4 px) ([algorithms/registration.md](algorithms/registration.md)) |
| `python examples/template_matching_demo.py` | Threshold 0.95: precision 1.000, recall 1.000 (180 components, 30 boards), location error ≤ 0.18 px; score < 0.95 beyond ±4° / ±5 % scale; 180° turn scores 0.951 ([algorithms/template_matching.md](algorithms/template_matching.md)) |
| `python examples/calibration_demo.py` | RMS 0.031 px (15 views); fx −0.06 %, cx −0.50 px; holdout residual ≤ 0.08 px; mm errors ≤ 0.16 mm after undistort + rectify ([algorithms/calibration.md](algorithms/calibration.md)) |
| `python examples/measurement_demo.py` | 6/6 shapes classified correctly; area error ≤ +0.44 %, perimeter −0.41 … −1.69 %, angle ≤ 0.03°, centre ≤ 0.224 px ([algorithms/measurement.md](algorithms/measurement.md)) |
| `python examples/detection_demo.py --scenes 20` | Exact count 20/20, holes 20/20 (unchanged) |
| acquisition / preprocessing / segmentation demos | Run (unchanged) |
| GitHub Actions | Not executed (KI-004) |

## Next recommended action

Phase 09 (Golden Sample Inspection), the last phase of the approved Phase 06–09 run.
