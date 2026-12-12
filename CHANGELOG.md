# Changelog

All notable changes are documented here. Format based on
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/); versions follow
[Semantic Versioning](https://semver.org/) (0.x while in development).

## [Unreleased]

### Added

- Project skeleton: `pyproject.toml`, `src/visionqc` package, smoke test.
- Development tooling: pytest, Ruff, pre-commit, pip-audit.
- Project documentation: CLAUDE.md, SECURITY.md, CONTRIBUTING.md, roadmap, progress,
  architecture, decisions, tasks, testing, benchmarks, datasets, learning and handoff docs.

### Changed

- GitHub Actions `security` workflow disabled until the account billing lock is resolved.

### Security

- Gitleaks secret scanning (pre-commit and CI over full history).
- `.gitignore` rules for secrets, local data, datasets and model weights.
- GitHub Actions workflow with read-only permissions and SHA-pinned actions.
- Dependabot for pip and GitHub Actions.
