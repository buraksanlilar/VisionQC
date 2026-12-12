# VisionQC

An open-source industrial machine vision system for automated visual inspection, defect
detection, geometric analysis, and quality control — built step by step as a portfolio project.

The engine is product-agnostic: which stages run for a product is meant to be selected by an
inspection profile (configuration), so the same engine can serve different product types.
PCB inspection (Phase 10) is planned as the first real-dataset application, not the only target.

> **Status: early development (Phases 00–02 completed).**
> Image acquisition and preprocessing are implemented. No inspection or defect detection
> exists yet; everything under "Planned" below is a goal, not a capability.

## Implemented

- **Acquisition** (`visionqc.acquisition`): validated image loading, folder iteration, video file
  and camera frame reading through one interface (camera path not tested on hardware).
- **Preprocessing** (`visionqc.preprocessing`): grayscale, resize, Gaussian/median/bilateral
  filters, histogram equalization, CLAHE, brightness/contrast, NL-means denoising; pipelines
  configured from JSON; side-by-side comparison images.
- Demos on synthetic data: `examples/acquisition_demo.py`, `examples/preprocessing_demo.py`.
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
```

A preprocessing pipeline is a JSON list of steps, e.g. `examples/preprocessing.json`:

```json
{"steps": [{"op": "gray"}, {"op": "median", "ksize": 3}, {"op": "clahe", "clip_limit": 2.0}]}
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

None yet. Only measured results will be published, in [docs/BENCHMARKS.md](docs/BENCHMARKS.md).

## Known limitations

Only acquisition and preprocessing exist; no inspection results yet. Camera input is untested,
and CI is disabled. See [docs/KNOWN_ISSUES.md](docs/KNOWN_ISSUES.md).

## Contributing and security

[CONTRIBUTING.md](CONTRIBUTING.md) · [SECURITY.md](SECURITY.md) · [CHANGELOG.md](CHANGELOG.md)

## License

[MIT](LICENSE)
