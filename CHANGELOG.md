# Changelog

All notable changes are documented here. Format based on
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/); versions follow
[Semantic Versioning](https://semver.org/) (0.x while in development).

## [Unreleased]

### Added

- `visionqc.pcb`: bare-PCB defect detection on DeepPCB pairs: validated split/annotation
  readers, XOR-checked phase-correlation alignment, ±1 px tolerance-band difference,
  thickness-filtered regions, rule-based topology classification (open, short, mousebite,
  spur, spurious copper, pin-hole) with reasons, class-based severity, DeepPCB-style matching
  and metrics; trainval sweep / test evaluation demo, synthetic tests; DeepPCB recorded in
  DATASETS.md, first entry in BENCHMARKS.md (Phase 10).
- `visionqc.golden`: golden-sample storage with ROIs, alignment, intensity normalisation,
  absdiff / tolerance-band / SSIM difference maps, defect region extraction, JSON-configured
  inspection and heat-map annotation; `visionqc.synthetic` defect generator (missing, rotated,
  shifted, particle, scratch, open) with truth masks; threshold-sweep demo, tests (Phase 09).
- `visionqc.registration`: ORB/SIFT features, ratio-test matching, RANSAC homography and
  image alignment (SIFT default) with a corner-error metric; `visionqc.synthetic` random
  PCB-like board layouts and rendering; ORB vs SIFT comparison demo, tests (Phase 08).
- `visionqc.matching`: template matching score maps (higher is better for all methods),
  multi-detection with non-maximum suppression and sub-pixel peaks, match annotation;
  `visionqc.synthetic` anti-aliased coverage rendering and a synthetic IC-like component;
  threshold/rotation/scale/lighting/noise sensitivity demo, tests (Phase 07).
- `visionqc.calibration`: chessboard corner detection with unique corner order, camera
  calibration (k3 fixed by default), undistortion of images and points, homography-based
  perspective correction, pixel scale from a board, JSON calibration files;
  `visionqc.synthetic` ray-traced distorted camera views with exact ground truth; calibration
  error analysis and millimetre-measurement demo, tests (Phase 06).
- `visionqc.measurement`: area, perimeter, length/width, aspect ratio, circularity, convex hull,
  solidity, orientation, centre, rule-based shape classification, centre distances and annotated
  measurement images; `visionqc.synthetic` supersampled shapes with analytic ground truth;
  error-table demo and tests (Phase 05).
- `visionqc.detection`: Sobel and Canny edges, contour-based object detection with boxes,
  rotated boxes, centroids and hole counts, connected-component counting, small-object removal,
  annotation; known-count demo and tests (Phase 04).
- `visionqc.segmentation`: fixed, Otsu and adaptive thresholds, HSV color range with hue
  wrap-around, masking, erosion/dilation/opening/closing, mask IoU; segmentation steps in JSON
  pipelines; lighting comparison demo and tests with known masks (Phase 03).
- `visionqc.preprocessing`: grayscale, resize, Gaussian/median/bilateral filters, histogram
  equalization, CLAHE, brightness/contrast, NL-means denoising; JSON-configured pipelines and
  side-by-side comparison images; tests on synthetic noisy images and a demo (Phase 02).
- `visionqc.acquisition`: validated image loading, folder iteration, video/camera frame
  reading and metadata, display helper; tests and a camera-free demo (Phase 01).
- Runtime dependencies: `numpy`, `opencv-python`.
- Project skeleton: `pyproject.toml`, `src/visionqc` package, smoke test.
- Development tooling: pytest, Ruff, pre-commit, pip-audit.
- Project documentation: CLAUDE.md, SECURITY.md, CONTRIBUTING.md, roadmap, progress,
  architecture, decisions, tasks, testing, benchmarks, datasets and handoff docs.

### Changed

- Teaching workflow removed; phases are implemented end to end (ADR-005). Learning docs deleted,
  roadmap "Learning" lines removed.
- GitHub Actions `security` workflow disabled until the account billing lock is resolved.

### Security

- Gitleaks secret scanning (pre-commit and CI over full history).
- `.gitignore` rules for secrets, local data, datasets and model weights.
- GitHub Actions workflow with read-only permissions and SHA-pinned actions.
- Dependabot for pip and GitHub Actions.
