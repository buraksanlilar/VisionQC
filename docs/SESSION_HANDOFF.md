# Session Handoff

_Last updated: 2026-12-12_

- **Phase:** 01 `COMPLETED` (approved 2026-12-12); Phase 02 `NOT_STARTED`
- **Step:** —
- **Most recent completed task:** T-0107 (Phase 01 tests + docs)
- **Recently modified:** `src/visionqc/acquisition.py`, `tests/test_acquisition.py`, `examples/acquisition_demo.py`, `pyproject.toml`, CLAUDE.md, docs
- **Key decisions:** ADR-001 Python 3.12 · ADR-002 `src` layout + venv/pip ·
  ADR-003 Gitleaks binary (not gitleaks-action, which is proprietary) · ADR-004 deps per phase · ADR-005 no teaching workflow
- **Unresolved:** CI blocked by GitHub account billing lock (KI-004); workflow disabled on GitHub — re-enable only when the maintainer says so. Exercises/knowledge checks only on request.
- **Latest tests:** pytest 16 passed; ruff clean; pre-commit 10/10; pip-audit clean
- **Exact next action:** wait — start Phase 02 only when the maintainer explicitly asks
- **Approval required:** yes — maintainer must request Phase 02
