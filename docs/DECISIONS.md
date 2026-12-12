# Architecture Decision Records

Accepted decisions are not reversed silently: a change requires a new ADR that supersedes the old one.

---

## ADR-001 — Python 3.12 as the development interpreter

- **Date:** 2026-12-12 · **Status:** Accepted
- **Context:** The machine had only Python 3.14. The project targets 3.11/3.12.
- **Problem:** Future dependencies (PyTorch, PySide6, ONNX Runtime, OpenCV) must all support
  the interpreter; the newest Python is usually the last to be supported by every wheel.
- **Alternatives:** 3.14 (newest, highest compatibility risk); 3.11 (oldest, fewer features);
  3.12 (mature, widely supported).
- **Decision:** Python 3.12 via the official Python install manager; `requires-python >= 3.11`.
- **Advantages:** broad wheel availability; stays within the specified range.
- **Disadvantages:** second interpreter on the machine; 3.11 is declared but not tested in CI.
- **Consequences:** re-check wheel availability whenever a heavy dependency is added.

## ADR-002 — `src/` layout with `pyproject.toml` and plain `venv` + `pip`

- **Date:** 2026-12-12 · **Status:** Accepted
- **Context:** Need a standard, maintainable project structure.
- **Alternatives:** flat layout; Poetry; uv; conda.
- **Decision:** `src/visionqc` package, `pyproject.toml` (setuptools backend), `python -m venv`,
  editable install `pip install -e ".[dev]"`.
- **Reasons:** standard library tooling only, so the concepts transfer everywhere. The `src`
  layout forces tests to import the *installed* package, catching packaging mistakes early.
- **Disadvantages:** no lock file; versions use lower bounds only (`>=`).
- **Consequences:** exact installed versions are recorded in docs/test reports. Revisit a lock
  file (e.g. `uv`/pip-tools) if reproducibility problems appear.

## ADR-003 — Secret scanning and supply-chain checks with free, open-source tools

- **Date:** 2026-12-12 · **Status:** Accepted
- **Context:** Public repository; accidental secret exposure must be prevented.
- **Alternatives:** `gitleaks-action` (not open source since v2: proprietary EULA);
  GitHub secret scanning alone (only after push); TruffleHog.
- **Decision:** Gitleaks (MIT) as a pre-commit hook and in CI by downloading the release binary
  and verifying its SHA-256. pip-audit for dependencies. Dependabot for updates. Actions and
  hooks pinned to commit SHAs. Workflow permissions `contents: read`.
- **Advantages:** blocks secrets before they leave the machine; CI rescans full history; no
  paid services or third-party license servers.
- **Disadvantages:** manual version bumps for the gitleaks binary in CI (version + checksum).
- **Consequences:** maintainer also enables GitHub Secret Scanning + Push Protection as a
  second layer (see [SECURITY.md](../SECURITY.md)).

## ADR-004 — Runtime dependencies added per phase

- **Date:** 2026-12-12 · **Status:** Accepted
- **Decision:** Phase 00 installs dev tools only. OpenCV, NumPy and Matplotlib are added in
  Phase 01 when first used; each later dependency is justified by an ADR.
- **Reasons:** minimal attack surface and install time; every dependency has a visible reason.
- **Update (Phase 01):** only `opencv-python` and `numpy` were needed; Matplotlib is deferred
  until a phase needs figures. `opencv-python` (with GUI) chosen over `-headless` for `cv2.imshow`;
  revisit in Phase 14 if it conflicts with PySide6.

## ADR-005 — No teaching workflow

- **Date:** 2026-12-12 · **Status:** Accepted (maintainer decision)
- **Decision:** Drop the educational objective. No theory lessons, exercises, knowledge checks or
  new learning notes. Each phase is implemented end to end, then stops at the approval gate.
- **Consequences:** `docs/LEARNING.md` and `docs/learning-notes/` removed (available in Git history);
  "Learning" lines removed from the roadmap.
  One phase at a time and the approval gate are unchanged.

## ADR-006 — Preprocessing pipelines as JSON step lists

- **Date:** 2026-12-12 · **Status:** Accepted
- **Context:** Phase 02 requires preprocessing to be configurable from data, not code.
- **Alternatives:** YAML (comments, but needs PyYAML and safe-loading care); TOML (stdlib
  `tomllib` reads it, but nested lists of tables are awkward for ordered steps); Python config
  files (code, not data).
- **Decision:** JSON via stdlib `json`: `{"steps": [{"op": "median", "ksize": 3}, ...]}`. Each `op`
  maps to a function in `preprocessing.OPERATIONS`; remaining keys are its keyword arguments.
  Structure is checked on load (size-capped at 1 MiB); names and parameter values are validated
  when the pipeline runs, and errors name the failing step.
- **Advantages:** no new dependency; config maps 1:1 to function signatures; safe to parse.
- **Disadvantages:** JSON has no comments; parameter documentation lives in the docstrings.
- **Related:** comparison images are built with OpenCV (`side_by_side`), so Matplotlib stays
  deferred (ADR-004).

## ADR-007 — Segmentation steps share the JSON pipeline

- **Date:** 2026-12-12 · **Status:** Accepted
- **Context:** Phase 03 thresholds and morphology must be configurable like preprocessing, and a
  typical chain runs preprocessing then segmentation (gray → blur → Otsu → opening).
- **Alternatives:** a separate segmentation config format (two files per setup, two runners);
  registering segmentation ops into `preprocessing.OPERATIONS` on import (hidden side effect).
- **Decision:** `apply_pipeline(image, steps, operations=None)` takes an optional op table;
  `segmentation.OPERATIONS` = preprocessing ops + `threshold`, `otsu`, `adaptive`, `hsv_range`,
  `erode`, `dilate`, `open`, `close`. Masks are uint8 0/255 gray images, so they flow through
  the same validation.
- **Consequences:** one config file per setup; the default op table stays preprocessing-only.
  Later phases extend the table the same way.

## ADR-008 — Detected objects as a frozen dataclass

- **Date:** 2026-12-12 · **Status:** Accepted
- **Context:** `find_objects` returns several values per object (contour, area, boxes, centroid,
  holes); later phases (measurement, decisions, GUI) consume them.
- **Alternatives:** tuples (positional, easy to misread); dicts (no type hints, typos pass
  silently); a class with methods (behaviour belongs in functions per ARCHITECTURE principles).
- **Decision:** `DetectedObject`, a frozen `dataclass` holding data only; computations stay in
  functions. Detection ops extend the pipeline table like ADR-007 (`detection.OPERATIONS`).
- **Consequences:** named, typed, immutable results; adding a field later is backward compatible
  for keyword access.
