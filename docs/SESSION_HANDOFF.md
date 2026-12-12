# Session Handoff

_Last updated: 2026-12-12_

- **Phase:** 02 `COMPLETED` (approved 2026-12-12); Phase 03 `NOT_STARTED`
- **Step:** —
- **Most recent completed task:** T-0204 (Phase 02 tests + docs)
- **Recently modified:** `src/visionqc/preprocessing.py`, `tests/test_preprocessing.py`,
  `examples/preprocessing_demo.py`, `examples/preprocessing.json`, docs
- **Key decisions:** ADR-001 Python 3.12 · ADR-002 `src` layout + venv/pip ·
  ADR-003 Gitleaks binary · ADR-004 deps per phase (Matplotlib still deferred) · ADR-005 no teaching ·
  ADR-006 JSON pipeline step lists
- **Notable finding:** `cv2.convertScaleAbs` takes the absolute value before saturating
  (0 − 50 → 50); `brightness_contrast` uses NumPy clipping instead (regression test added).
- **Unresolved:** CI blocked by GitHub billing lock (KI-004), workflow disabled. KI-007 NL-means vs impulse noise.
- **Latest tests:** pytest 64 passed; ruff clean; see PROGRESS for pre-commit / pip-audit
- **Exact next action:** wait — start Phase 03 only when the maintainer explicitly asks
- **Approval required:** yes — maintainer must request Phase 03
