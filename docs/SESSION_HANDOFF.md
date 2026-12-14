# Session Handoff

_Last updated: 2026-12-14_

- **Phase:** 07 `COMPLETED` (approved in advance); Phase 08 next. The maintainer approved
  running Phases 06–09 back to back (2026-12-14), one local commit per phase, stopping before
  Phase 10 (PCB, real data), which is done together with the maintainer.
- **Step:** —
- **Most recent completed task:** T-0704 (Phase 07 tests + docs)
- **Recently modified:** `src/visionqc/matching.py` (new), `src/visionqc/synthetic.py`
  (coverage rendering, `draw_component`), `tests/test_matching.py`,
  `examples/template_matching_demo.py`, `docs/algorithms/template_matching.md`, docs
- **Key decisions:** ADR-001 … ADR-009 (see DECISIONS) · ADR-010 calibration on ray-traced
  synthetic views, SB corner detector with unique corner order, k3 fixed by default, JSON storage ·
  ADR-011 NCC template matching, NMSBoxes, anti-aliased synthetic parts
- **Notable findings:** calibration RMS 0.031 px; a free k3 trades off with k2 at the same RMS
  (test setup: k3 −0.71); perspective dominates mm errors (single scale: up to 8 mm), lens
  distortion ~1 mm, both corrected ≤ 0.16 mm; Otsu over the board biased object size by ~1 px.
  Template matching: perfect separation at 0.95 but margin < 0.05 (body dominates NCC);
  180° turned part scores 0.951; binary rendering quantized locations (fixed by anti-aliasing).
- **Unresolved:** CI blocked by GitHub billing lock (KI-004), workflow disabled. No real camera
  calibrated (KI-013).
- **Latest tests:** pytest 186 passed; ruff clean; pre-commit and pip-audit: see PROGRESS
- **Exact next action:** Phase 08 — Feature Matching and Image Registration (approved run)
- **Approval required:** no for Phases 08–09; yes before Phase 10
