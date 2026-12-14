# Tasks

Only tasks of the currently approved phase are worked on. IDs: `T-PPNN` (phase PP, task NN) from Phase 01 on; Phase 00 used `T-0NN`.
Completed tasks of finished phases are archived at the bottom.

## In Progress

| ID | Phase | Description | Depends on | Acceptance criteria |
|----|-------|-------------|------------|---------------------|

## Ready

| ID | Phase | Description | Depends on | Acceptance criteria |
|----|-------|-------------|------------|---------------------|

## Blocked

None.

## Backlog

- T-012 — maintainer enables GitHub Secret Scanning, Push Protection, Dependabot alerts, private vulnerability reporting (optional, any time).
- T-013 — re-enable `security` workflow and verify CI green once the billing lock is resolved (KI-004). Only on maintainer request.

- T-009 / T-010 — Phase 00 exercise and knowledge check: cancelled (ADR-005).


## Completed

| ID | Phase | Description | Result |
|----|-------|-------------|--------|
| T-000 | 00 | Inspect repository and environment | Only LICENSE + initial commit; Python 3.14 only |
| T-001 | 00 | Install Python 3.12, create `.venv` | Python 3.12.10 venv |
| T-002 | 00 | `pyproject.toml`, `src/visionqc`, smoke test | Editable install works |
| T-003 | 00 | Install dev tools | pytest, ruff, pre-commit, pip-audit installed |
| T-004 | 00 | `.gitignore`, `.gitattributes` | Secrets, envs, data, weights ignored |
| T-005 | 00 | Root docs: CLAUDE, README, SECURITY, CONTRIBUTING, CHANGELOG | Created |
| T-006 | 00 | pre-commit with Gitleaks, SHA-pinned | Hooks installed and run |
| T-007 | 00 | CI security workflow + Dependabot | Files created; not yet run on GitHub |
| T-008 | 00 | `docs/` documentation set | Created |
| T-0101 | 01 | Install `opencv-python`, `numpy` | OpenCV 5.1.0, NumPy 2.5.5; added to `pyproject.toml` |
| T-0102 | 01 | `load_image()` with validation | Missing/dir/empty/too-large/non-image/truncated PNG/non-ASCII path tested |
| T-0103 | 01 | `iter_images()` | Sorted, extension filter, bad files logged and skipped |
| T-0104 | 01 | `iter_frames()` + `video_info()` for file or camera index | Generated MJPG video read; invalid sources rejected |
| T-0105 | 01 | `show()` display helper | Gray/BGR via `cv2.imshow`; not unit-tested (needs a display) |
| T-0106 | 01 | `examples/acquisition_demo.py` | Runs without a camera |
| T-0107 | 01 | Tests + docs | 16 passed, ruff clean, pre-commit 10/10 |
| T-0201 | 02 | `preprocessing.py`: gray, resize, Gaussian/median/bilateral, equalize, CLAHE, brightness/contrast, NL-means denoise | Done |
| T-0202 | 02 | JSON pipeline: `load_pipeline()`, `apply_pipeline()` with per-step errors | Done |
| T-0203 | 02 | `side_by_side()` comparison image + `examples/preprocessing_demo.py` | Done |
| T-0204 | 02 | Tests on synthetic noisy images + docs | 64 passed, ruff clean, pre-commit 10/10 |
| T-0301 | 03 | `segmentation.py`: fixed/Otsu/adaptive thresholds, HSV range (hue wrap), `apply_mask`, erode/dilate/open/close, `mask_iou` | Done |
| T-0302 | 03 | Segmentation steps in JSON pipelines (`apply_pipeline(..., operations)`, ADR-007) + `examples/segmentation.json` | Done |
| T-0303 | 03 | Lighting comparison experiment `examples/segmentation_demo.py` + `docs/algorithms/segmentation.md` | Done |
| T-0304 | 03 | Tests with known masks + docs | 93 passed, ruff clean |
| T-0401 | 04 | `detection.py`: Sobel magnitude, Canny, `find_objects` (contours, hierarchy holes, boxes, centroid), `count_components`, `remove_small`, `annotate` | Done |
| T-0402 | 04 | Detection steps in JSON pipelines (`detection.OPERATIONS`) + `examples/detection.json` | Done |
| T-0403 | 04 | `examples/detection_demo.py` known-count evaluation + `docs/algorithms/detection.md` | 20/20 scenes exact |
| T-0404 | 04 | Tests + docs | 121 passed, ruff clean |
| T-0501 | 05 | `synthetic.py`: supersampled disc/polygon masks, rectangle and ellipse points (analytic ground truth) | Done |
| T-0502 | 05 | `measurement.py`: area, perimeter, length/width, aspect, circularity, convex hull, solidity, angle, centre, vertices; `classify_shape`; `distance`, `distance_matrix`; `annotate_measurements` | Done |
| T-0503 | 05 | `examples/measurement_demo.py` error tables + `docs/algorithms/measurement.md` | All 6 shapes classified correctly |
| T-0504 | 05 | Tests + docs | 146 passed, ruff clean |
| T-0601 | 06 | `synthetic.py`: `chessboard_plane`, `camera_rays`, `render_plane` (ray-traced distorted pinhole views, exact truth) | Done |
| T-0602 | 06 | `calibration.py`: `board_points`, `find_corners` (SB, unique order), `calibrate`, `undistort`, `undistort_points`, `perspective_warp`, `pixels_per_unit`, JSON save/load | Done |
| T-0603 | 06 | `examples/calibration_demo.py` error analysis + mm measurement, `docs/algorithms/calibration.md` | RMS 0.031 px; mm errors ≤ 0.16 |
| T-0604 | 06 | Tests + docs | 168 passed, ruff clean |
| T-0701 | 07 | `synthetic.py`: `polygon_coverage`, `disc_coverage` (anti-aliasing), `draw_component`, `component_extent` | Done |
| T-0702 | 07 | `matching.py`: `match_template`, `find_matches` (peaks, NMS, sub-pixel), `Match`, `box_iou`, `annotate_matches` | Done |
| T-0703 | 07 | `examples/template_matching_demo.py` sensitivity experiments + `docs/algorithms/template_matching.md` | P = R = 1.000 at 0.95 on 30 boards |
| T-0704 | 07 | Tests + docs | 186 passed, ruff clean |
| T-0801 | 08 | `synthetic.py`: `random_board`, `render_board` (PCB-like layouts, local-window rendering) | Done |
| T-0802 | 08 | `registration.py`: `detect_features`, `match_features`, `estimate_homography`, `align`, `corner_error` | Done |
| T-0803 | 08 | `examples/registration_demo.py` ORB vs SIFT + sweeps, `docs/algorithms/registration.md` | SIFT 30/30 accurate, median 0.20 px |
| T-0804 | 08 | Tests + docs | 198 passed, ruff clean |
| T-0901 | 09 | `synthetic.add_defects` (6 defect kinds, truth masks, visible placement) | Done |
| T-0902 | 09 | `golden.py`: storage, ROI, normalisation, SSIM, difference maps, `extract_defects`, `inspect`, `load_config`, `annotate_defects` | Done |
| T-0903 | 09 | `examples/golden_sample_demo.py` + `golden.json`, threshold sweep, `docs/algorithms/golden_sample.md` | tolerance 20: recall 0.908, 0 false regions |
| T-0904 | 09 | Tests + docs | 220 passed, ruff clean |
| T-1001 | 10 | Verify DeepPCB / VisA terms and format, clone DeepPCB locally, record in DATASETS.md | DeepPCB research use only, commit `08e98c4` |
| T-1002 | 10 | `pcb.py`: split/annotation readers, translation alignment, tolerance-band difference, regions, topology classification, severity, DeepPCB matching + metrics | Done |
| T-1003 | 10 | `examples/pcb_demo.py` + `pcb.json`, trainval sweep, test evaluation, `docs/algorithms/pcb_inspection.md`, B-001 | test det F1 0.891, cls F1 0.844 |
| T-1004 | 10 | Tests (synthetic binary boards, no dataset needed) + docs | 244 passed, ruff clean |
| T-011 | 00 | First commit + push | Pushed; CI not run (billing lock), workflow disabled |
