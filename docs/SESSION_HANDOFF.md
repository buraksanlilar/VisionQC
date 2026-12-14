# Session Handoff

_Last updated: 2026-12-14_

- **Phase:** 08 `COMPLETED` (approved in advance); Phase 09 next. The maintainer approved
  running Phases 06–09 back to back (2026-12-14), one local commit per phase, stopping before
  Phase 10 (PCB, real data), which is done together with the maintainer.
- **Step:** —
- **Most recent completed task:** T-0804 (Phase 08 tests + docs)
- **Recently modified:** `src/visionqc/registration.py` (new), `src/visionqc/synthetic.py`
  (`random_board`, `render_board`), `tests/test_registration.py`,
  `examples/registration_demo.py`, `docs/algorithms/registration.md`, docs
- **Key decisions:** ADR-001 … ADR-009 (see DECISIONS) · ADR-010 calibration on ray-traced
  synthetic views, SB corner detector with unique corner order, k3 fixed by default, JSON storage ·
  ADR-011 NCC template matching, NMSBoxes, anti-aliased synthetic parts · ADR-012 SIFT +
  ratio + RANSAC default registration
- **Notable findings:** calibration RMS 0.031 px; a free k3 trades off with k2 at the same RMS
  (test setup: k3 −0.71); perspective dominates mm errors (single scale: up to 8 mm), lens
  distortion ~1 mm, both corrected ≤ 0.16 mm; Otsu over the board biased object size by ~1 px.
  Template matching: perfect separation at 0.95 but margin < 0.05 (body dominates NCC);
  180° turned part scores 0.951; binary rendering quantized locations (fixed by anti-aliasing).
  Registration: SIFT median 0.20 px, ORB 1–4 px (pyramid keypoints); gain changes remain in
  the aligned difference image, so Phase 09 needs intensity normalisation.
- **Unresolved:** CI blocked by GitHub billing lock (KI-004), workflow disabled. No real camera
  calibrated (KI-013).
- **Latest tests:** pytest 198 passed; ruff clean; pre-commit and pip-audit: see PROGRESS
- **Exact next action:** Phase 09 — Golden Sample Inspection (last phase of the approved run)
- **Approval required:** no for Phase 09; yes before Phase 10
