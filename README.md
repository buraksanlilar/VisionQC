# VisionQC

An open-source industrial machine vision system for automated visual inspection, defect
detection, geometric analysis, and quality control — built step by step as a learning and
portfolio project.

> **Status: early development (Phase 00 — project initialization).**
> No inspection features are implemented yet. Everything under "Planned" below is a goal,
> not a capability.

## Implemented

- Project skeleton (`src/` layout, `pyproject.toml`)
- Development tooling: pytest, Ruff, pre-commit, Gitleaks secret scanning, pip-audit
- CI security workflow and Dependabot configuration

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

Nothing is implemented beyond tooling. See [docs/KNOWN_ISSUES.md](docs/KNOWN_ISSUES.md).

## Contributing and security

[CONTRIBUTING.md](CONTRIBUTING.md) · [SECURITY.md](SECURITY.md) · [CHANGELOG.md](CHANGELOG.md)

## License

[MIT](LICENSE)
