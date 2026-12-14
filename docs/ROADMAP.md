# VisionQC Roadmap

Statuses: `NOT_STARTED` · `IN_PROGRESS` · `BLOCKED` · `AWAITING_APPROVAL` · `COMPLETED`.
A phase is `COMPLETED` only when its acceptance criteria are met **and** the maintainer approves.
Each phase follows the 6-step protocol in [CLAUDE.md](../CLAUDE.md#phase-execution-protocol).
Every phase's prerequisite includes approval of the previous phase.

| # | Phase | Status |
|---|-------|--------|
| 00 | Project Initialization | COMPLETED |
| 01 | Image Acquisition | COMPLETED |
| 02 | Image Preprocessing | COMPLETED |
| 03 | Thresholding and Segmentation | COMPLETED |
| 04 | Object Detection and Contour Analysis | COMPLETED |
| 05 | Geometric Analysis and Measurement | COMPLETED |
| 06 | Camera Geometry and Calibration | COMPLETED |
| 07 | Template Matching | COMPLETED |
| 08 | Feature Matching and Image Registration | COMPLETED |
| 09 | Golden Sample Inspection | COMPLETED |
| 10 | PCB Defect Detection | NOT_STARTED |
| 11 | Industrial Dataset Integration | NOT_STARTED |
| 12 | Quality Decision Engine | NOT_STARTED |
| 13 | Virtual Production Line | NOT_STARTED |
| 14 | Professional Desktop Dashboard | NOT_STARTED |
| 15 | AI-Based Anomaly Detection | NOT_STARTED |
| 16 | Hybrid Inspection Pipeline | NOT_STARTED |
| 17 | Data Storage and Analytics | NOT_STARTED |
| 18 | TCP/IP and Industrial Integration | NOT_STARTED |
| 19 | Testing and Benchmarking | NOT_STARTED |
| 20 | GitHub Documentation and Portfolio Preparation | NOT_STARTED |
| 21 | LinkedIn Showcase | NOT_STARTED |

---

## Phase 00 — Project Initialization · `COMPLETED`

**Objectives:** clean, reproducible, secure development environment; persistent documentation.
**Prerequisites:** none.
**Tasks:** see T-000 … T-008 in [TASKS.md](TASKS.md).

**Acceptance criteria**

- [x] Python environment verified (3.12 venv)
- [x] Essential dev dependencies installed (pytest, Ruff, pre-commit, pip-audit)
- [x] Git repository configured (`.gitignore`, `.gitattributes`)
- [x] Minimal project structure (`src/visionqc`, `tests`, `docs`)
- [x] CLAUDE.md, README.md, SECURITY.md, CONTRIBUTING.md, CHANGELOG.md created
- [x] Persistent documentation initialized (docs/*.md)
- [x] Development roadmap documented
- [x] Task tracking initialized
- [x] Session continuity protocol documented
- [x] Security requirements documented
- [x] Gitleaks + pre-commit configured; GitHub Actions security workflow; Dependabot
- [x] First commit pushed
- [ ] CI observed green — **deferred**: GitHub account billing lock, workflow disabled (KI-004)
- [x] Maintainer approval (2026-12-12)

**Deliverable:** a clean environment ready for computer vision development. No algorithms.

---

## Phase 01 — Image Acquisition · `COMPLETED`

**Objectives:** load images, folders and videos reliably; optional camera behind the same interface.
**Tasks:** image loading with validation; folder iteration; video frame reading; metadata extraction;
corrupted-file handling; display helper; camera source sharing the video interface; example script.
**Acceptance criteria**

- [x] Invalid/corrupted inputs raise clear errors
- [x] Tests with synthetic images and a generated video
- [x] Example app runs without a camera
- [ ] Camera path verified on real hardware — not tested (no camera used); same code path as video
- [x] Maintainer approval (2026-12-12)
**Deliverable:** reusable `acquisition` module + working example.

## Phase 02 — Image Preprocessing · `COMPLETED`

**Objectives:** configurable preprocessing operations with visual comparisons.
**Tasks:** grayscale, resize, Gaussian/median/bilateral filters, histogram equalization, CLAHE,
brightness/contrast, noise reduction; side-by-side comparison figures.
**Acceptance criteria**

- [x] Operations configurable from data: JSON pipeline (`examples/preprocessing.json`), ADR-006
- [x] Tests on synthetic noisy images (Gaussian and salt-and-pepper noise, low contrast)
- [x] Side-by-side comparison images (`examples/preprocessing_demo.py`)
- [x] Maintainer approval (2026-12-12)
**Deliverable:** `preprocessing` module.

## Phase 03 — Thresholding and Segmentation · `COMPLETED`

**Objectives:** separate products from background under varying lighting.
**Tasks:** binary/inverse/adaptive/Otsu thresholds, HSV color segmentation, masking,
erosion/dilation/opening/closing; lighting comparison experiment.
**Acceptance criteria**

- [x] Documented comparison across lighting conditions ([algorithms/segmentation.md](algorithms/segmentation.md))
- [x] Tests with known masks (`tests/test_segmentation.py`)
- [x] Maintainer approval (2026-12-12)
**Deliverable:** `segmentation` module.

## Phase 04 — Object Detection and Contour Analysis · `COMPLETED`

**Objectives:** detect, count and annotate objects.
**Tasks:** edges, contours, counting, bounding/rotated boxes, centroids, small-object filtering, visualization.
**Acceptance criteria**

- [x] Correct counts on synthetic images with known object counts (tests: 10 random scenes +
  noisy pipeline scene; demo: 20/20 scenes, [algorithms/detection.md](algorithms/detection.md))
- [x] Maintainer approval (2026-12-12)
**Deliverable:** object detection and annotation application (`examples/detection_demo.py`).

## Phase 05 — Geometric Analysis and Measurement · `COMPLETED`

**Objectives:** pixel-based geometric measurement engine.
**Tasks:** area, perimeter, width/height, aspect ratio, circularity, solidity, convex hull,
shape classification, angle, center, inter-object distance.
**Acceptance criteria**

- [x] Measurements verified against synthetic shapes with analytically known values
  (`tests/test_measurement.py`; error tables in [algorithms/measurement.md](algorithms/measurement.md))
- [x] Maintainer approval (2026-12-12)
**Deliverable:** annotated measurement image (`examples/measurement_demo.py`).

## Phase 06 — Camera Geometry and Calibration · `COMPLETED`

**Objectives:** understand and demonstrate calibration without hardware.
**Tasks:** calibration from public/synthetic chessboard images, undistortion, perspective correction,
pixel-to-mm with known reference, error analysis.
**Acceptance criteria**

- [x] Reprojection error reported from a real run (synthetic views: RMS 0.031 px, holdout
  0.015–0.078 px; [algorithms/calibration.md](algorithms/calibration.md))
- [x] Limitations documented (synthetic only, KI-013 … KI-015)
- [x] Maintainer approval (approved in advance 2026-12-14 for the Phase 06–09 run)
**Deliverable:** calibration and perspective correction demo (`examples/calibration_demo.py`).

## Phase 07 — Template Matching · `COMPLETED`

**Objectives:** reference-based pattern detection.
**Tasks:** matching, scoring, multi-detection, thresholds, NMS, scale/rotation sensitivity experiments.
**Acceptance criteria**

- [x] Sensitivity experiments documented with measured results (threshold, rotation, scale,
  lighting, noise; [algorithms/template_matching.md](algorithms/template_matching.md))
- [x] Maintainer approval (approved in advance 2026-12-14 for the Phase 06–09 run)
**Deliverable:** known-component detector (`visionqc.matching`, `examples/template_matching_demo.py`).

## Phase 08 — Feature Matching and Image Registration · `COMPLETED`

**Objectives:** robust alignment of inspection image to reference.
**Tasks:** ORB and SIFT, BF/KNN matching, ratio test, RANSAC homography, alignment; ORB vs SIFT comparison.
**Acceptance criteria**

- [x] Alignment error measured on synthetically transformed images (30 random homographies +
  rotation/scale/ratio/noise sweeps; [algorithms/registration.md](algorithms/registration.md))
- [x] Maintainer approval (approved in advance 2026-12-14 for the Phase 06–09 run)
**Deliverable:** image alignment module (`visionqc.registration`, `examples/registration_demo.py`).

## Phase 09 — Golden Sample Inspection · `COMPLETED`

**Objectives:** compare products against a known-good reference.
**Tasks:** golden sample registration/storage, alignment, absdiff, ROI, SSIM, difference maps,
defect region extraction, configurable thresholds.
**Acceptance criteria**

- [x] Synthetic defects detected and localized (6 kinds × 20 boards; tolerance at 20: recall
  0.908, 0 false regions, opens 9/20; [algorithms/golden_sample.md](algorithms/golden_sample.md))
- [x] Threshold behavior documented (sweeps for absdiff, tolerance, SSIM incl. defect-free boards)
- [x] Maintainer approval (approved in advance 2026-12-14 for the Phase 06–09 run)
**Deliverable:** golden-sample comparison with defect highlighting (`visionqc.golden`,
`examples/golden_sample_demo.py`, `examples/golden.json`).

## Phase 10 — PCB Defect Detection · `COMPLETED`

**Objectives:** PCB inspection on real dataset images.
**Prerequisites:** dataset license/format verified (DeepPCB, VisA) and recorded in [DATASETS.md](DATASETS.md).
**Tasks:** alignment, reference comparison, localization, classification where supported,
boxes, rule-based severity. Bare-PCB data is not used to claim assembled-component inspection.
**Acceptance criteria**

- [x] Dataset licence/format verified and recorded (DeepPCB research-use only; VisA terms noted)
- [x] Results measured against dataset ground truth (DeepPCB test, 500 pairs: detection F1
  0.891, class-aware F1 0.844; parameters from trainval only;
  [algorithms/pcb_inspection.md](algorithms/pcb_inspection.md))
- [x] Maintainer approval (2026-12-14)
**Deliverable:** PCB inspection demo (`visionqc.pcb`, `examples/pcb_demo.py`, `examples/pcb.json`).

## Phase 11 — Industrial Dataset Integration · `NOT_STARTED`

**Objectives:** reusable dataset interface for evaluation.
**Tasks:** loaders, metadata, normal/defect separation, annotation and mask parsing,
visualization, reproducible seeded splits. Small subsets only.
**Acceptance criteria:** licenses verified; splits reproducible; no restricted data committed.
**Deliverable:** dataset interface + documented evaluation set.

## Phase 12 — Quality Decision Engine · `NOT_STARTED`

**Objectives:** explainable PASS / FAIL / REVIEW decisions.
**Tasks:** configurable rules and profiles, geometric tolerances, defect thresholds, structured results
(product ID, timestamp, status, defects, measurements, time, method, reason).
**Acceptance criteria:** every decision carries a reason; rule tests cover boundaries.
**Deliverable:** configurable decision engine.

## Phase 13 — Virtual Production Line · `NOT_STARTED`

**Objectives:** clearly labeled simulation of products arriving at an inspection station.
**Tasks:** streaming, arrival rate, IDs, demo defect ratio, start/pause/resume/stop, queue,
history, counters, yield, timing, defect distribution.
**Acceptance criteria:** configured defect ratio never reported as detection performance; clean shutdown.
**Deliverable:** running virtual production line.

## Phase 14 — Professional Desktop Dashboard · `NOT_STARTED`

**Objectives:** PySide6 application resembling a modern machine vision platform.
**Tasks:** dark theme, main dashboard, screens (live inspection, golden samples, configuration,
production line, history, analytics, settings, algorithm comparison), zoom/pan, comparison slider,
heatmap overlay, ROI selection, threshold adjustment, export.
**Acceptance criteria:** GUI stays responsive during inspection; engine has no GUI imports.
**Deliverable:** desktop application.

## Phase 15 — AI-Based Anomaly Detection · `NOT_STARTED`

**Prerequisites:** classical pipeline functional.
**Tasks:** understandable baseline, then one stronger method (e.g. PaDiM/PatchCore); scores, heatmaps,
threshold selection, evaluation, CPU inference, optional GPU.
**Acceptance criteria:** AUROC measured on a documented split; safe model loading.
**Deliverable:** AI anomaly module with heatmaps.

## Phase 16 — Hybrid Inspection Pipeline · `NOT_STARTED`

**Objectives:** combine classical and AI inspection configurably.
**Tasks:** classical-only / AI-only / hybrid pipelines, explainable reasons, performance comparison.
**Acceptance criteria:** comparison based on measured results; trade-offs documented.
**Deliverable:** hybrid engine.

## Phase 17 — Data Storage and Analytics · `NOT_STARTED`

**Tasks:** SQLite inspection records, search/filter, CSV export, production stats, defect charts.
**Acceptance criteria:** schema documented; queries tested.
**Deliverable:** persistent history + analytics view.

## Phase 18 — TCP/IP and Industrial Integration · `NOT_STARTED`

**Tasks:** localhost server, JSON messages, framing, timeouts, validation, simulated client.
**Acceptance criteria:** SECURITY.md network controls implemented and tested; no PLC claims.
**Deliverable:** TCP/IP demo with simulated automation client.

## Phase 19 — Testing and Benchmarking · `NOT_STARTED`

**Tasks:** unit/integration/regression tests; benchmark scripts for accuracy, precision, recall, F1,
confusion matrix, FAR/FRR, AUROC, IoU, latency, FPS, throughput, CPU/memory; environment recorded.
**Acceptance criteria:** every number in [BENCHMARKS.md](BENCHMARKS.md) reproducible by a script.
**Deliverable:** benchmark report from real measurements.

## Phase 20 — GitHub Documentation and Portfolio Preparation · `NOT_STARTED`

**Tasks:** README with demo, screenshots, architecture, install, usage, datasets, algorithms,
benchmarks, limitations; diagrams; user guide; technical report; license compliance review.
**Deliverable:** release-ready repository.

## Phase 21 — LinkedIn Showcase · `NOT_STARTED`

**Tasks:** 45–60 s demo video, English and Turkish posts, demo script, recording checklist,
repository description. Only real, measured results shown.
**Deliverable:** showcase materials.
