# Tasks

Only tasks of the currently approved phase are worked on. IDs: `T-PPNN` (phase PP, task NN) from Phase 01 on; Phase 00 used `T-0NN`.
Completed tasks of finished phases are archived at the bottom.

## In Progress

| ID | Phase | Description | Depends on | Acceptance criteria |
|----|-------|-------------|------------|---------------------|

## Awaiting approval

| ID | Phase | Description | Depends on | Result |
|----|-------|-------------|------------|--------|
| T-0201 | 02 | `preprocessing.py`: gray, resize, Gaussian/median/bilateral, equalize, CLAHE, brightness/contrast, NL-means denoise | — | Done, awaiting approval |
| T-0202 | 02 | JSON pipeline: `load_pipeline()`, `apply_pipeline()` with per-step errors | T-0201 | Done, awaiting approval |
| T-0203 | 02 | `side_by_side()` comparison image + `examples/preprocessing_demo.py` | T-0201 | Done, awaiting approval |
| T-0204 | 02 | Tests on synthetic noisy images + docs | T-0201..3 | 64 passed, ruff clean |

## Ready

| ID | Phase | Description | Depends on | Acceptance criteria |
|----|-------|-------------|------------|---------------------|

## Blocked

None.

## Backlog

- T-012 — maintainer enables GitHub Secret Scanning, Push Protection, Dependabot alerts, private vulnerability reporting (optional, any time).
- T-013 — re-enable `security` workflow and verify CI green once the billing lock is resolved (KI-004). Only on maintainer request.

- T-009 / T-010 — Phase 00 exercise (Gitleaks demo) and knowledge check: deferred, only on maintainer request.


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
| T-008 | 00 | `docs/` documentation set + learning note | Created |
| T-0101 | 01 | Install `opencv-python`, `numpy` | OpenCV 5.1.0, NumPy 2.5.5; added to `pyproject.toml` |
| T-0102 | 01 | `load_image()` with validation | Missing/dir/empty/too-large/non-image/truncated PNG/non-ASCII path tested |
| T-0103 | 01 | `iter_images()` | Sorted, extension filter, bad files logged and skipped |
| T-0104 | 01 | `iter_frames()` + `video_info()` for file or camera index | Generated MJPG video read; invalid sources rejected |
| T-0105 | 01 | `show()` display helper | Gray/BGR via `cv2.imshow`; not unit-tested (needs a display) |
| T-0106 | 01 | `examples/acquisition_demo.py` | Runs without a camera |
| T-0107 | 01 | Tests + docs | 16 passed, ruff clean, pre-commit 10/10 |
| T-011 | 00 | First commit + push | Pushed; CI not run (billing lock), workflow disabled |
