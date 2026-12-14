# Architecture

## Current architecture (Phase 10)

- `src/visionqc/acquisition.py` — functions only:
  `load_image` (size check → `cv2.imdecode`, clear errors), `iter_images` (sorted folder,
  skips bad files with a warning), `iter_frames` / `video_info` (video file **or** camera index
  through one `cv2.VideoCapture` path; URLs/pipelines rejected), `show` (`cv2.imshow`).
- Images are `uint8` NumPy arrays, BGR `(H, W, 3)` or gray `(H, W)`.
- `src/visionqc/preprocessing.py` — functions `f(image, **params) -> image`: `to_gray`, `resize`,
  `gaussian_blur`, `median_blur`, `bilateral_filter`, `equalize_hist`, `clahe` (contrast ops work
  on the LAB L channel for color), `brightness_contrast`, `denoise` (NL-means).
  `OPERATIONS` maps config names to functions; `apply_pipeline(image, steps)` runs a list of
  `{"op": name, **params}` steps; `load_pipeline(path)` reads them from JSON (ADR-006).
  `side_by_side` builds labelled comparison images with OpenCV.
- `src/visionqc/segmentation.py` — masks are uint8 0/255 `(H, W)`. Thresholds (gray or BGR in):
  `threshold`, `otsu` / `otsu_with_value`, `adaptive`; `hsv_range` (BGR, hue wraps through 0);
  `apply_mask`; morphology `erode`, `dilate`, `opening`, `closing`; `mask_iou` for evaluation.
  `segmentation.OPERATIONS` extends the preprocessing op table so one JSON pipeline goes from
  image to mask (ADR-007).
- `src/visionqc/detection.py` — `sobel` (gradient magnitude), `canny`; `find_objects(mask)` →
  list of `DetectedObject` (frozen dataclass: contour, area, bbox, rotated box, centroid, holes;
  ADR-008) from `RETR_CCOMP` contours; `count_components`, `remove_small` (connected
  components); `annotate` draws results on a copy. `detection.OPERATIONS` adds `sobel`, `canny`,
  `remove_small` to the pipeline table.
- `src/visionqc/measurement.py` — `measure(mask, objects)` → list of `Measurement` (frozen
  dataclass: area, perimeter, length, width, aspect ratio, circularity, convex area, solidity,
  angle, centre, hull, vertices); `classify_shape` (rule-based), `distance`, `distance_matrix`,
  `annotate_measurements`. Pixel units, conventions in ADR-009.
- `src/visionqc/synthetic.py` — supersampled shape masks with analytic geometry (tests, demos);
  `camera_rays` + `render_plane` render an analytic plane (`chessboard_plane`) through a
  distorted pinhole camera for calibration ground truth (ADR-010); anti-aliased coverage
  functions and `draw_component` (IC-like part) for matching ground truth (ADR-011);
  `random_board` / `render_board` build editable PCB-like layouts (ADR-012);
  `add_defects` renders defects with ground-truth masks (ADR-013).
- `src/visionqc/calibration.py` — `Calibration` frozen dataclass (camera matrix, distortion,
  size, RMS, per-view errors, used views); `board_points`, `find_corners` (SB detector, unique
  corner order), `calibrate`, `undistort`, `undistort_points`, `perspective_warp` (homography),
  `pixels_per_unit`; JSON `save_calibration` / `load_calibration`.
- `src/visionqc/matching.py` — `match_template` (higher-is-better score maps),
  `find_matches` (local maxima + `cv2.dnn.NMSBoxes` + sub-pixel peak) → list of `Match`
  (frozen dataclass), `box_iou`, `annotate_matches`.
- `src/visionqc/registration.py` — `detect_features` (ORB/SIFT), `match_features` (2-NN +
  ratio test), `estimate_homography` (RANSAC), `align` → `Registration` (homography, warped
  image, counts; SIFT default), `corner_error` for evaluation.
- `src/visionqc/golden.py` — `save_golden` / `load_golden` (PNG + JSON), `roi_mask`,
  `normalize_intensity`, `ssim_map`, `difference_map` (absdiff / tolerance / ssim),
  `extract_defects` → `Defect`, `inspect` → `InspectionResult` (align → mask → normalise →
  difference → regions), `load_config` (JSON `inspect` arguments), `annotate_defects`.
- `src/visionqc/pcb.py` — bare-PCB template comparison for binarised pairs (ADR-014):
  `load_split` / `read_annotations` (DeepPCB layout, path and value validation),
  `align_translation` (windowed phase correlation, XOR-checked), `classify` (topology change
  → class + reason), `inspect_pair` → `PcbResult` with `PcbDefect`s (box, class, severity,
  area, polarity, reason), `box_iou` / `match` / `evaluate` (DeepPCB matching rule).
  Independent of `golden` (binary data, translation only).
- `examples/acquisition_demo.py`, `examples/preprocessing_demo.py` (+ `preprocessing.json`),
  `examples/segmentation_demo.py` (+ `segmentation.json`), `examples/detection_demo.py`
  (+ `detection.json`), `examples/measurement_demo.py`, `examples/calibration_demo.py`,
  `examples/template_matching_demo.py`, `examples/registration_demo.py`,
  `examples/golden_sample_demo.py` (+ `golden.json`) —
  runnable demos on synthetic data; `examples/pcb_demo.py` (+ `pcb.json`) on DeepPCB
  (local, git-ignored `datasets/`).

```
VisionQC/
├── src/visionqc/      # importable package (src layout)
├── tests/             # pytest tests
├── examples/          # runnable demo scripts
├── docs/              # project documentation
├── .github/           # CI security workflow, Dependabot
└── pyproject.toml     # metadata, dependencies, tool config
```

## Target architecture

The intended end state. Modules are created only when their phase starts, so this will evolve.

```mermaid
flowchart TD
    subgraph Inputs
        IMG[Static image] & DIR[Image folder] & VID[Recorded video] & SIM[Virtual production line] & CAM[Camera - optional]
    end
    Inputs --> ACQ[Acquisition]
    ACQ --> PRE[Preprocessing]
    PRE --> SEG[Segmentation]
    SEG --> DET[Object detection]
    DET --> FEAT[Feature extraction]
    FEAT --> GEO[Geometric analysis]
    GEO --> REF[Reference comparison]
    REF --> CLS[Classical defect detection]
    CLS --> AI[AI anomaly detection]
    AI --> DEC{Decision engine}
    DEC -->|PASS / FAIL / REVIEW| OUT
    subgraph OUT[Outputs]
        GUI[Desktop dashboard] & DB[Inspection history] & REP[Reports] & TCP[TCP/IP]
    end
```

Not every image passes through every stage: the stages run per product are selected by an
**inspection profile** (configuration), not hardcoded.

## Principles

- **Engine independent of GUI.** `visionqc` core modules never import GUI code; the GUI
  (Phase 14) calls the engine and renders its results. This keeps the engine testable and
  reusable from scripts, the production line simulator and TCP/IP integration.
- **Interchangeable inputs.** All sources yield frames through one simple interface so a USB
  camera can be added later without touching algorithms (Phase 01).
- **Functions first.** Algorithms are plain functions taking and returning NumPy arrays / simple
  data; classes only where state is real (e.g. a video source, the production line).
- **Configuration as data.** Thresholds and profiles live in config files, not code.

## Planned details (filled in when introduced)

| Topic | Phase |
|-------|-------|
| Input source interface | 01 |
| Configuration format | 02 (JSON pipeline steps, ADR-006); inspection profiles later |
| Structured inspection result | 12 |
| Threading model (producer-consumer) | 13 |
| GUI ↔ engine boundary (signals, worker threads) | 14 |
| Storage schema | 17 |
| Network message format | 18 |

## Error handling strategy

Validate at boundaries (files, configs, network messages) and raise specific exceptions with
clear English messages. Inner algorithm functions assume validated inputs. Errors in one
product's inspection must not crash a running production line (Phase 13).
