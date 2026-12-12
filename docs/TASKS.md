# Tasks

Only tasks of the currently approved phase are worked on. IDs: `T-PPN` (phase PP, task N).
Completed tasks of finished phases are archived at the bottom.

## In Progress

| ID | Phase | Description | Depends on | Acceptance criteria |
|----|-------|-------------|------------|---------------------|


## Ready

| ID | Phase | Description | Depends on | Acceptance criteria |
|----|-------|-------------|------------|---------------------|


## Blocked

None.

## Backlog

- T-012 — maintainer enables GitHub Secret Scanning, Push Protection, Dependabot alerts, private vulnerability reporting (optional, any time).
- T-013 — re-enable `security` workflow and verify CI green once the billing lock is resolved (KI-004). Only on maintainer request.

- T-009 / T-010 — Phase 00 exercise (Gitleaks demo) and knowledge check: deferred, only on maintainer request.

Phase 01 tasks are defined when Phase 01 starts (see [ROADMAP.md](ROADMAP.md#phase-01--image-acquisition--not_started)).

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
| T-011 | 00 | First commit + push | Pushed; CI not run (billing lock), workflow disabled |
