# Session Handoff

_Last updated: 2026-12-12_

- **Phase:** 03 `COMPLETED` (approved 2026-12-12); Phase 04 `NOT_STARTED`
- **Step:** —
- **Most recent completed task:** T-0304 (Phase 03 tests + docs)
- **Recently modified:** `src/visionqc/segmentation.py` (new), `src/visionqc/preprocessing.py`
  (`apply_pipeline` gained `operations`), `tests/test_segmentation.py`,
  `examples/segmentation_demo.py`, `examples/segmentation.json`, `docs/algorithms/segmentation.md`, docs
- **Key decisions:** ADR-001 Python 3.12 · ADR-002 `src` layout + venv/pip ·
  ADR-003 Gitleaks binary · ADR-004 deps per phase (Matplotlib still deferred) · ADR-005 no teaching ·
  ADR-006 JSON pipeline step lists · ADR-007 segmentation ops share the JSON pipeline
- **Notable findings:** red disc (BGR 40,40,200) is isoluminant with gray 88, invisible to gray
  methods; Otsu can land exactly on an object level with multimodal histograms; OpenCV's 3x3
  ellipse kernel is a cross, so opening clips square corners; HSV speckles on dark noisy
  background (KI-008); global thresholds fail under gradients (KI-009).
- **Unresolved:** CI blocked by GitHub billing lock (KI-004), workflow disabled.
- **Latest tests:** pytest 93 passed; ruff clean; pre-commit 10/10; pip-audit clean
- **Exact next action:** wait — start Phase 04 only when the maintainer explicitly asks
- **Approval required:** yes — maintainer must request Phase 04
