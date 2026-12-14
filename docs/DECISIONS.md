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

## ADR-009 — Measurement conventions and synthetic ground truth

- **Date:** 2026-12-12 · **Status:** Accepted
- **Context:** Phase 05 must verify measurements against analytic values, and later phases
  (calibration, golden sample, decisions) need stable units and angle conventions.
- **Decision:**
  - Pixel-index coordinates (OpenCV); angles in `[0, 180)` CCW on screen from +x, from pixel
    moments rather than `minAreaRect` (whose angle convention changed across OpenCV versions).
  - Area = pixel count of the object's component; perimeter = `arcLength` after
    `approxPolyDP(1 px)`; length/width = raw `minAreaRect` sides (no empirical +1 correction:
    it would trade the −1 px axis-aligned bias for a +1 px bias on rotated shapes).
  - Ground truth from `visionqc.synthetic`: continuous shapes rasterized by 8x supersampling and
    50 % coverage, kept in the package so tests and demos share it.
- **Alternatives:** raw `arcLength` (orientation-dependent, up to ~7 % high); chain-code
  weighted perimeter estimators (more code for similar accuracy here); cv2 drawing without
  supersampling (integer geometry only, truth ambiguous by ±0.5 px).
- **Consequences:** documented error levels (see `docs/algorithms/measurement.md`); all values
  in pixels until Phase 06 adds a scale.

## ADR-010 — Calibration on ray-traced synthetic views

- **Date:** 2026-12-14 · **Status:** Accepted
- **Context:** Phase 06 needs calibration with measurable error but no camera is available, and
  public chessboard image sets have no ground-truth intrinsics.
- **Decision:**
  - Render views in `visionqc.synthetic` by tracing supersampled rays through OpenCV's own
    distortion model (`undistortPoints` to convergence) onto an analytic plane; truth is
    `projectPoints` of the same camera. Rays are computed once per camera (the slow part).
  - Corners: `findChessboardCornersSB` with the accuracy flag (lower mean error than classic +
    `cornerSubPix`, measured); order normalised so corner 0 touches the black outer square when
    `columns + rows` is odd, so rectification never flips the board.
  - `calibrate` fixes k3 = 0 by default (free k3 traded off with k2 in the test setup);
    `flags` stays open for wide-angle lenses.
  - Calibration stored as validated JSON (no pickle, NumPy `.npz` or OpenCV YAML).
  - Millimetres via undistortion + plane homography (`perspective_warp`) at a chosen px/mm.
- **Alternatives:** warping a texture with `initUndistortRectifyMap` (map goes the wrong way for
  rendering, needs inversion anyway); public sample images (no truth, licence checks); `cv2.FileStorage`
  YAML (harder to validate).
- **Consequences:** errors are exact against truth but optimistic for real lenses (KI-013).

## ADR-011 — Template matching with normalized correlation and anti-aliased synthetic parts

- **Date:** 2026-12-14 · **Status:** Accepted
- **Context:** Phase 07 needs a known-component detector and measured sensitivity.
- **Decision:**
  - `cv2.matchTemplate` with `TM_CCOEFF_NORMED` by default (gain/offset invariant, measured);
    all methods return higher-is-better scores.
  - Candidates are 3x3 local maxima above the threshold, then `cv2.dnn.NMSBoxes` (already
    installed with OpenCV; no own NMS code); parabola sub-pixel refinement.
  - No rotation/scale search: the experiments define the usable range instead (±4°, ±5 %).
  - `synthetic` gained coverage functions (`polygon_coverage`, `disc_coverage`) so parts are
    anti-aliased; binary rasterization had quantized the location of edges lying on pixel
    centres to whole pixels (observed up to 0.3 px error).
- **Alternatives:** own NMS (more code, same result); rotation-sampled template banks (cost
  grows with angle steps; deferred until a phase needs it); feature matching (Phase 08).
- **Consequences:** simple, fast detector for fixed-pose parts; orientation errors of
  symmetric-looking parts are not caught (KI-016).

## ADR-012 — SIFT + ratio test + RANSAC homography as default registration

- **Date:** 2026-12-14 · **Status:** Accepted
- **Context:** Phase 09 compares an inspection image with a golden sample pixel by pixel, so
  the alignment must be sub-pixel to a pixel accurate, not just roughly right.
- **Decision:** `align` uses SIFT (2000 features), brute-force 2-NN matching with Lowe's ratio
  0.75, `findHomography` RANSAC 3 px, and refuses results with fewer than 10 inliers. ORB stays
  selectable. Synthetic PCB-like boards (`random_board`, `render_board`) live in `synthetic`
  so Phases 08 and 09 share them.
- **Alternatives:** ORB default (2x faster, but 1–4 px corner errors and coarse at 135°/0.67x,
  measured); FLANN matching (faster for large sets, not needed at 2000 features); USAC/MAGSAC
  variants of `findHomography` (not compared yet); ECC refinement (extra step, deferred until
  an accuracy need is measured).
- **Consequences:** ≤ 1 px corner error in all measured non-extreme cases at ~55 ms per pair
  (indicative); planar scenes only (KI-018).

## ADR-013 — Golden-sample comparison with a tolerance band by default

- **Date:** 2026-12-14 · **Status:** Accepted
- **Context:** after registration (≤ ~0.5 px error) the residual misalignment, exposure change
  and noise must not be reported as defects, while small real defects must be.
- **Decision:**
  - `inspect` = align (SIFT) → valid area (coverage, ROIs, border margin) → global gain/offset
    normalisation → difference map → threshold + closing + `min_area` → regions.
  - Three difference methods measured side by side; default `tolerance` (distance outside the
    golden sample's 3x3 min/max), threshold 20: lowest response on defect-free captures
    (≤ 11 vs 32 absdiff, 93 SSIM), so the threshold has a pixel-level margin.
  - Golden samples stored as PNG + JSON metadata; inspection settings as a JSON object of
    `inspect` arguments (`examples/golden.json`), unknown keys rejected.
  - Synthetic defects with exact truth masks (`synthetic.add_defects`).
- **Alternatives:** absdiff (finds more thin-trace opens, but its margin relies on
  `min_area`); SSIM (most sensitive to faint changes, highest noise response); per-pixel
  variation models trained on several good samples (needs a set of golden images; later).
- **Consequences:** robust against sub-pixel misalignment, blind to changes narrower than the
  band on thin features (KI-019). Threshold and method stay configurable per product.

## ADR-014 — DeepPCB with translation alignment, tolerance band and topology rules

- **Date:** 2026-12-14 · **Status:** Accepted
- **Context:** Phase 10 needs real PCB images with ground truth. DeepPCB provides defect-free
  templates, boxes and six classes, which fits the golden-sample approach. It is binarised,
  roughly pre-aligned, and its boxes are padded about 10 px. VisA has no templates, and its
  PCB subsets appear to be assembled boards.
- **Decision:**
  - DeepPCB (research use only, not redistributed) for Phase 10; parameters tuned on
    `trainval`, reported once on `test`.
  - New module `visionqc.pcb`. The Phase 09 `golden.inspect` (grey levels, SIFT homography,
    intensity normalisation) is not reused, because the images are binary and only
    translated.
  - Alignment: Hanning-windowed phase correlation, kept only if it reduces the copper XOR.
  - Difference: ±1 px tolerance band on copper masks. Regions must contain a 4x4 square.
  - Classification: rule-based topology change (component counts) per polarity, with a
    `reason` string. Severity: class table.
  - Detection boxes padded by 10 px to follow the dataset's annotation convention.
    Evaluation reimplements the dataset script's greedy IoU > 0.33 rule.
- **Alternatives:** SIFT homography (155/1000 trainval pairs under 10 inliers, ~10x slower);
  unchecked phase correlation (rare catastrophic shifts); grey-level `golden.inspect`
  (redundant on binary data); a learned detector (not needed at 0.89 F1 with classical CV;
  would need the training split and confidences for mAP).
- **Consequences:** test F1 0.891 for detection and 0.844 class-aware. The method is tied to
  binarised, translation-only pairs. Real acquisitions would need the Phase 08/09 path
  (homography, grey-level difference) first. Thin-defect misses and open/mousebite confusion
  remain (KI-021, KI-022).
