# Session Handoff

_Last updated: 2026-12-14_

- **Phase:** 06 `COMPLETED` (approved in advance); Phase 07 next. The maintainer approved
  running Phases 06–09 back to back (2026-12-14), one local commit per phase, stopping before
  Phase 10 (PCB, real data), which is done together with the maintainer.
- **Step:** —
- **Most recent completed task:** T-0604 (Phase 06 tests + docs)
- **Recently modified:** `src/visionqc/calibration.py` (new), `src/visionqc/synthetic.py`
  (camera rendering), `tests/test_calibration.py`, `examples/calibration_demo.py`,
  `docs/algorithms/calibration.md`, docs
- **Key decisions:** ADR-001 … ADR-009 (see DECISIONS) · ADR-010 calibration on ray-traced
  synthetic views, SB corner detector with unique corner order, k3 fixed by default, JSON storage
- **Notable findings:** calibration RMS 0.031 px; a free k3 trades off with k2 at the same RMS
  (test setup: k3 −0.71); perspective dominates mm errors (single scale: up to 8 mm), lens
  distortion ~1 mm, both corrected ≤ 0.16 mm; Otsu over the board biased object size by ~1 px.
- **Unresolved:** CI blocked by GitHub billing lock (KI-004), workflow disabled. No real camera
  calibrated (KI-013).
- **Latest tests:** pytest 168 passed; ruff clean; pre-commit and pip-audit: see PROGRESS
- **Exact next action:** Phase 07 — Template Matching (part of the approved run)
- **Approval required:** no for Phases 07–09; yes before Phase 10
