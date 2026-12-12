# VisionQC Roadmap

Statuses: `NOT_STARTED` · `IN_PROGRESS` · `BLOCKED` · `AWAITING_APPROVAL` · `COMPLETED`.
A phase is `COMPLETED` only when its acceptance criteria are met **and** the maintainer approves.
Each phase follows the 10-step protocol in [CLAUDE.md](../CLAUDE.md#phase-execution-protocol).
Every phase's prerequisite includes approval of the previous phase.

| # | Phase | Status |
|---|-------|--------|
| 00 | Project Initialization | COMPLETED |
| 01 | Image Acquisition | COMPLETED |
| 02 | Image Preprocessing | AWAITING_APPROVAL |
| 03 | Thresholding and Segmentation | NOT_STARTED |
| 04 | Object Detection and Contour Analysis | NOT_STARTED |
| 05 | Geometric Analysis and Measurement | NOT_STARTED |
| 06 | Camera Geometry and Calibration | NOT_STARTED |
| 07 | Template Matching | NOT_STARTED |
| 08 | Feature Matching and Image Registration | NOT_STARTED |
| 09 | Golden Sample Inspection | NOT_STARTED |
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
**Learning:** virtual environments, dependency management, Python project layout (`src/`),
Git workflow, modular architecture, secret scanning and supply-chain basics.
**Tasks:** see T-000 … T-010 in [TASKS.md](TASKS.md).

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
- [x] Educational workflow documented
- [x] Security requirements documented
- [x] Gitleaks + pre-commit configured; GitHub Actions security workflow; Dependabot
- [x] First commit pushed
- [ ] CI observed green — **deferred**: GitHub account billing lock, workflow disabled (KI-004)
- [x] Maintainer approval (2026-12-12)

**Deliverable:** a clean environment ready for computer vision development. No algorithms.

---

## Phase 01 — Image Acquisition · `COMPLETED`

**Objectives:** load images, folders and videos reliably; optional camera behind the same interface.
**Learning:** pixels, dimensions, channels, BGR vs RGB, NumPy arrays, dtypes, video frames, FPS, resolution.
**Tasks:** image loading with validation; folder iteration; video frame reading; metadata extraction;
corrupted-file handling; display helper; camera source sharing the video interface; example script.
**Acceptance criteria**

- [x] Invalid/corrupted inputs raise clear errors
- [x] Tests with synthetic images and a generated video
- [x] Example app runs without a camera
- [ ] Camera path verified on real hardware — not tested (no camera used); same code path as video
- [x] Maintainer approval (2026-12-12)
**Deliverable:** reusable `acquisition` module + working example.

## Phase 02 — Image Preprocessing · `AWAITING_APPROVAL`

**Objectives:** configurable preprocessing operations with visual comparisons.
**Learning:** convolution, kernels, spatial filtering, histograms, noise, contrast.
**Tasks:** grayscale, resize, Gaussian/median/bilateral filters, histogram equalization, CLAHE,
brightness/contrast, noise reduction; side-by-side comparison figures.
**Acceptance criteria**

- [x] Operations configurable from data: JSON pipeline (`examples/preprocessing.json`), ADR-006
- [x] Tests on synthetic noisy images (Gaussian and salt-and-pepper noise, low contrast)
- [x] Side-by-side comparison images (`examples/preprocessing_demo.py`)
- [ ] Maintainer approval
**Deliverable:** `preprocessing` module.

## Phase 03 — Thresholding and Segmentation · `NOT_STARTED`

**Objectives:** separate products from background under varying lighting.
**Learning:** binary images, global vs local thresholds, Otsu, HSV, morphology, structuring elements.
**Tasks:** binary/inverse/adaptive/Otsu thresholds, HSV color segmentation, masking,
erosion/dilation/opening/closing; lighting comparison experiment.
**Acceptance criteria:** documented comparison across lighting conditions; tests with known masks.
**Deliverable:** `segmentation` module.

## Phase 04 — Object Detection and Contour Analysis · `NOT_STARTED`

**Objectives:** detect, count and annotate objects.
**Learning:** gradients, Sobel, Canny, contours, hierarchy, moments, connected components.
**Tasks:** edges, contours, counting, bounding/rotated boxes, centroids, small-object filtering, visualization.
**Acceptance criteria:** correct counts on synthetic images with known object counts.
**Deliverable:** object detection and annotation application.

## Phase 05 — Geometric Analysis and Measurement · `NOT_STARTED`

**Objectives:** pixel-based geometric measurement engine.
**Learning:** Euclidean distance, coordinate systems, descriptors, convex geometry, orientation, uncertainty.
**Tasks:** area, perimeter, width/height, aspect ratio, circularity, solidity, convex hull,
shape classification, angle, center, inter-object distance.
**Acceptance criteria:** measurements verified against synthetic shapes with analytically known values.
**Deliverable:** annotated measurement image.

## Phase 06 — Camera Geometry and Calibration · `NOT_STARTED`

**Objectives:** understand and demonstrate calibration without hardware.
**Learning:** pinhole model, intrinsics/extrinsics, distortion, projection, reprojection error, homography.
**Tasks:** calibration from public/synthetic chessboard images, undistortion, perspective correction,
pixel-to-mm with known reference, error analysis.
**Acceptance criteria:** reported reprojection error from a real run; limitations documented.
**Deliverable:** calibration and perspective correction demo.

## Phase 07 — Template Matching · `NOT_STARTED`

**Objectives:** reference-based pattern detection.
**Learning:** cross-correlation, NCC, similarity metrics, false positives, thresholds, limitations.
**Tasks:** matching, scoring, multi-detection, thresholds, NMS, scale/rotation sensitivity experiments.
**Acceptance criteria:** sensitivity experiments documented with measured results.
**Deliverable:** known-component detector.

## Phase 08 — Feature Matching and Image Registration · `NOT_STARTED`

**Objectives:** robust alignment of inspection image to reference.
**Learning:** keypoints, descriptors, Hamming distance, ratio test, RANSAC, invariance, registration.
**Tasks:** ORB and SIFT, BF/KNN matching, ratio test, RANSAC homography, alignment; ORB vs SIFT comparison.
**Acceptance criteria:** alignment error measured on synthetically transformed images.
**Deliverable:** image alignment module.

## Phase 09 — Golden Sample Inspection · `NOT_STARTED`

**Objectives:** compare products against a known-good reference.
**Learning:** reference-based inspection, subtraction, SSIM, illumination sensitivity, alignment errors, tolerances.
**Tasks:** golden sample registration/storage, alignment, absdiff, ROI, SSIM, difference maps,
defect region extraction, configurable thresholds.
**Acceptance criteria:** synthetic defects detected and localized; threshold behavior documented.
**Deliverable:** golden-sample comparison with defect highlighting.

## Phase 10 — PCB Defect Detection · `NOT_STARTED`

**Objectives:** PCB inspection on real dataset images.
**Prerequisites:** dataset license/format verified (DeepPCB, VisA) and recorded in [DATASETS.md](DATASETS.md).
**Tasks:** alignment, reference comparison, localization, classification where supported,
boxes, rule-based severity. Bare-PCB data is not used to claim assembled-component inspection.
**Acceptance criteria:** results measured against dataset ground truth.
**Deliverable:** PCB inspection demo.

## Phase 11 — Industrial Dataset Integration · `NOT_STARTED`

**Objectives:** reusable dataset interface for evaluation.
**Learning:** dataset quality, class imbalance, data leakage, ground truth, annotation formats.
**Tasks:** loaders, metadata, normal/defect separation, annotation and mask parsing,
visualization, reproducible seeded splits. Small subsets only.
**Acceptance criteria:** licenses verified; splits reproducible; no restricted data committed.
**Deliverable:** dataset interface + documented evaluation set.

## Phase 12 — Quality Decision Engine · `NOT_STARTED`

**Objectives:** explainable PASS / FAIL / REVIEW decisions.
**Learning:** rule-based systems, thresholds, false acceptance/rejection, confidence calibration, tolerances.
**Tasks:** configurable rules and profiles, geometric tolerances, defect thresholds, structured results
(product ID, timestamp, status, defects, measurements, time, method, reason).
**Acceptance criteria:** every decision carries a reason; rule tests cover boundaries.
**Deliverable:** configurable decision engine.

## Phase 13 — Virtual Production Line · `NOT_STARTED`

**Objectives:** clearly labeled simulation of products arriving at an inspection station.
**Learning:** queues, producer-consumer, threading, throughput, latency, resource management.
**Tasks:** streaming, arrival rate, IDs, demo defect ratio, start/pause/resume/stop, queue,
history, counters, yield, timing, defect distribution.
**Acceptance criteria:** configured defect ratio never reported as detection performance; clean shutdown.
**Deliverable:** running virtual production line.

## Phase 14 — Professional Desktop Dashboard · `NOT_STARTED`

**Objectives:** PySide6 application resembling a modern machine vision platform.
**Learning:** event-driven programming, signals/slots, worker threads, GUI architecture.
**Tasks:** dark theme, main dashboard, screens (live inspection, golden samples, configuration,
production line, history, analytics, settings, algorithm comparison), zoom/pan, comparison slider,
heatmap overlay, ROI selection, threshold adjustment, export.
**Acceptance criteria:** GUI stays responsive during inspection; engine has no GUI imports.
**Deliverable:** desktop application.

## Phase 15 — AI-Based Anomaly Detection · `NOT_STARTED`

**Prerequisites:** classical pipeline functional.
**Learning:** neural networks, CNNs, feature maps, embeddings, transfer learning, autoencoders,
reconstruction error, loss, gradient descent.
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

**Learning:** relational databases, SQL, schemas, indexes, transactions, aggregation.
**Tasks:** SQLite inspection records, search/filter, CSV export, production stats, defect charts.
**Acceptance criteria:** schema documented; queries tested.
**Deliverable:** persistent history + analytics view.

## Phase 18 — TCP/IP and Industrial Integration · `NOT_STARTED`

**Learning:** TCP vs UDP, sockets, ports, framing, serialization, automation integration concepts.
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
