# Contributing to VisionQC

## Setup

See [README.md](README.md#installation-development). Run `pre-commit install` once per clone.

## Coding standards

- Python 3.11+, `src/visionqc/` package layout.
- Ruff for linting and formatting (config in `pyproject.toml`, line length 100).
- Readable code first: meaningful names, focused functions, type hints where they help.
- Plain functions unless state or multiple implementations justify a class.
- Validate inputs at boundaries; raise clear errors in English.
- No hardcoded paths; keep configuration separate from algorithms.
- The vision engine must not import GUI code.
- Seed all randomness used in experiments or tests.

## Branches

`main` is always working. Work on short-lived branches:

- `phase-NN/short-description` — phase work, e.g. `phase-01/image-loading`
- `fix/short-description`, `docs/short-description`, `chore/short-description`

## Commit messages

[Conventional Commits](https://www.conventionalcommits.org/), imperative mood, English:

```
feat(acquisition): load images from a folder
fix(preprocessing): handle single-channel input in CLAHE
docs: update progress for phase 01
test(segmentation): add Otsu threshold cases
chore: pin pre-commit hooks
```

Types: `feat`, `fix`, `docs`, `test`, `refactor`, `perf`, `chore`, `ci`, `security`.

## Testing

- New behavior needs tests; bug fixes need a regression test.
- `pytest` and `ruff check .` must pass. See [docs/TESTING.md](docs/TESTING.md).
- Never report results that were not actually run.

## Documentation

Update the relevant docs in the same change: [CHANGELOG.md](CHANGELOG.md) (`Unreleased`),
[docs/PROGRESS.md](docs/PROGRESS.md), [docs/TASKS.md](docs/TASKS.md), and when affected
[docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) / [docs/DECISIONS.md](docs/DECISIONS.md).

## Review and workflow

1. Pick a task from [docs/TASKS.md](docs/TASKS.md) in the current phase.
2. Branch, implement, test, document.
3. `pre-commit run --all-files` (includes secret scanning).
4. Open a pull request; CI must pass. Reviews check correctness, tests, readability,
   security and that docs match the code.
5. Squash-merge into `main`.

Security issues: follow [SECURITY.md](SECURITY.md), not public issues.
