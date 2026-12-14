# VisionQC

An open-source industrial machine vision system for automated visual inspection, defect
detection, geometric analysis, and quality control — built step by step as a portfolio project.

The engine is product-agnostic: which stages run for a product is meant to be selected by an
inspection profile (configuration), so the same engine can serve different product types.
PCB inspection (Phase 10) is the first real-dataset application, not the only target.

> **Status: early development (Phases 00–10 completed).**
> Image acquisition, preprocessing, segmentation, object detection/counting, geometric
> measurement, camera calibration, template matching, image registration and golden-sample
> defect detection are implemented and evaluated on synthetic data. Bare-PCB defect
> detection is evaluated on the public DeepPCB dataset. Everything under "Planned" below is
> a goal, not a capability.

## Implemented

- **Acquisition** (`visionqc.acquisition`): validated image loading, folder iteration, video file
  and camera frame reading through one interface (camera path not tested on hardware).
- **Preprocessing** (`visionqc.preprocessing`): grayscale, resize, Gaussian/median/bilateral
  filters, histogram equalization, CLAHE, brightness/contrast, NL-means denoising; pipelines
  configured from JSON; side-by-side comparison images.
- **Segmentation** (`visionqc.segmentation`): fixed/Otsu/adaptive thresholds, HSV color ranges,
  masking, morphology (erode, dilate, open, close); lighting comparison on synthetic scenes in
  [docs/algorithms/segmentation.md](docs/algorithms/segmentation.md).
- **Detection** (`visionqc.detection`): Sobel/Canny edges, object detection from masks
  (contours, holes, bounding and rotated boxes, centroids), counting, small-object removal and
  annotation; see [docs/algorithms/detection.md](docs/algorithms/detection.md).
- **Measurement** (`visionqc.measurement`): area, perimeter, length/width, circularity,
  solidity, orientation, centre, shape classification and distances, in pixels; verified against
  analytic shapes in [docs/algorithms/measurement.md](docs/algorithms/measurement.md).
- **Calibration** (`visionqc.calibration`): chessboard calibration, undistortion, perspective
  correction and pixel-to-mm scale; errors measured on ray-traced synthetic views in
  [docs/algorithms/calibration.md](docs/algorithms/calibration.md).
- **Template matching** (`visionqc.matching`): normalized cross-correlation, multi-detection
  with non-maximum suppression and sub-pixel peaks; sensitivity to threshold, rotation, scale,
  lighting and noise in [docs/algorithms/template_matching.md](docs/algorithms/template_matching.md).
- **Registration** (`visionqc.registration`): ORB/SIFT features, ratio test, RANSAC
  homography, alignment to a reference; ORB vs SIFT errors in
  [docs/algorithms/registration.md](docs/algorithms/registration.md).
- **Golden-sample inspection** (`visionqc.golden`): comparison with a stored known-good image
  (alignment, normalisation, absdiff / tolerance band / SSIM, defect regions, JSON config);
  threshold sweeps on synthetic defects in
  [docs/algorithms/golden_sample.md](docs/algorithms/golden_sample.md).
- **PCB defect detection** (`visionqc.pcb`): bare-board template comparison on DeepPCB
  (translation alignment, ±1 px tolerance band, rule-based topology classification of the
  six DeepPCB classes, severity, dataset-style evaluation). On the test split: detection F1
  0.891, class-aware F1 0.844, in
  [docs/algorithms/pcb_inspection.md](docs/algorithms/pcb_inspection.md). The dataset is
  research-use only and is not included; see [docs/DATASETS.md](docs/DATASETS.md).
- Demos on synthetic data: `examples/acquisition_demo.py`, `examples/preprocessing_demo.py`,
  `examples/segmentation_demo.py`, `examples/detection_demo.py`, `examples/measurement_demo.py`,
  `examples/calibration_demo.py`, `examples/template_matching_demo.py`,
  `examples/registration_demo.py`, `examples/golden_sample_demo.py`.
- Tooling: pytest, Ruff, pre-commit, Gitleaks secret scanning, pip-audit, Dependabot.
  The CI workflow exists but is currently disabled (see known issues).

## Planned

Image acquisition (images, folders, videos, optional camera) → preprocessing → segmentation →
object detection → geometric measurement → camera calibration → template and feature
matching → golden-sample inspection → PCB defect detection → quality decision engine
(PASS / FAIL / REVIEW) → virtual production line → PySide6 desktop dashboard → AI anomaly
detection → inspection history and analytics → TCP/IP integration → measured benchmarks.

See the full plan in [docs/ROADMAP.md](docs/ROADMAP.md) and the current state in
[docs/PROGRESS.md](docs/PROGRESS.md).

## Requirements

- Windows (primary target; other OSes untested)
- Python 3.11 or 3.12 (developed on 3.12)
- No camera or GPU required

## Installation (development)

```powershell
git clone https://github.com/buraksanlilar/VisionQC.git
cd VisionQC
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -e ".[dev]"
pre-commit install
```

## Quick start

```powershell
python examples/preprocessing_demo.py --out results   # writes comparison PNGs to results/
python examples/segmentation_demo.py --out results    # lighting comparison table + PNGs
python examples/detection_demo.py --out results       # known-count scenes + annotated PNGs
python examples/measurement_demo.py --out results     # measured vs analytic error table + PNG
python examples/calibration_demo.py --out results     # calibration errors + mm measurement
python examples/template_matching_demo.py --out results  # detection P/R + sensitivity
python examples/registration_demo.py --out results    # ORB vs SIFT alignment errors
python examples/golden_sample_demo.py --out results   # defect detection threshold sweep
python examples/pcb_demo.py --out results             # DeepPCB test split (dataset cloned first)
```

A pipeline is a JSON list of steps, e.g. `examples/preprocessing.json` or, from image to mask,
`examples/segmentation.json`:

```json
{"steps": [{"op": "gray"}, {"op": "gaussian", "ksize": 5}, {"op": "otsu"}, {"op": "open", "ksize": 5}]}
```

## Development commands

```powershell
pytest                       # run tests
ruff check .                 # lint
ruff format .                # format
pre-commit run --all-files   # all local checks, including secret scanning
pip-audit                    # check installed dependencies for known vulnerabilities
```

## Architecture

See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md). The vision engine is kept independent from
the GUI so it can be tested and reused on its own.

## Benchmarks

Only measured results are published, in [docs/BENCHMARKS.md](docs/BENCHMARKS.md) (currently:
DeepPCB test-split accuracy and time per pair).

## Known limitations

Results up to golden-sample inspection come from synthetic images. The only real data is
DeepPCB: binarised, pre-aligned bare-board image pairs, so these results do not cover raw
camera images or assembled boards. No real camera has been used. The default golden-sample method misses
small changes on thin features such as trace opens; touching objects are counted as one.
Camera input is untested and CI is disabled. See [docs/KNOWN_ISSUES.md](docs/KNOWN_ISSUES.md).

## Contributing and security

[CONTRIBUTING.md](CONTRIBUTING.md) · [SECURITY.md](SECURITY.md) · [CHANGELOG.md](CHANGELOG.md)

## License

[MIT](LICENSE)
