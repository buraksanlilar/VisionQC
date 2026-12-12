# Architecture Decision Records

Accepted decisions are not reversed silently: a change requires a new ADR that supersedes the old one.

---

## ADR-001 — Python 3.12 as the development interpreter

- **Date:** 2026-12-12 · **Status:** Accepted
- **Context:** The machine had only Python 3.14. The project targets 3.11/3.12.
- **Problem:** Future dependencies (PyTorch, PySide6, ONNX Runtime, OpenCV) must all support
  the interpreter; the newest Python is usually the last to be supported by every wheel.
- **Alternatives:** 3.14 (newest, highest compatibility risk); 3.11 (oldest, fewer features);
  3.12 (mature, widely supported).
- **Decision:** Python 3.12 via the official Python install manager; `requires-python >= 3.11`.
- **Advantages:** broad wheel availability; stays within the specified range.
- **Disadvantages:** second interpreter on the machine; 3.11 is declared but not tested in CI.
- **Consequences:** re-check wheel availability whenever a heavy dependency is added.

## ADR-002 — `src/` layout with `pyproject.toml` and plain `venv` + `pip`

- **Date:** 2026-12-12 · **Status:** Accepted
- **Context:** Need a standard, teachable project structure.
- **Alternatives:** flat layout; Poetry; uv; conda.
- **Decision:** `src/visionqc` package, `pyproject.toml` (setuptools backend), `python -m venv`,
  editable install `pip install -e ".[dev]"`.
- **Reasons:** standard library tooling only, so the concepts transfer everywhere. The `src`
  layout forces tests to import the *installed* package, catching packaging mistakes early.
- **Disadvantages:** no lock file; versions use lower bounds only (`>=`).
- **Consequences:** exact installed versions are recorded in docs/test reports. Revisit a lock
  file (e.g. `uv`/pip-tools) if reproducibility problems appear.

## ADR-003 — Secret scanning and supply-chain checks with free, open-source tools

- **Date:** 2026-12-12 · **Status:** Accepted
- **Context:** Public repository; accidental secret exposure must be prevented.
- **Alternatives:** `gitleaks-action` (not open source since v2: proprietary EULA);
  GitHub secret scanning alone (only after push); TruffleHog.
- **Decision:** Gitleaks (MIT) as a pre-commit hook and in CI by downloading the release binary
  and verifying its SHA-256. pip-audit for dependencies. Dependabot for updates. Actions and
  hooks pinned to commit SHAs. Workflow permissions `contents: read`.
- **Advantages:** blocks secrets before they leave the machine; CI rescans full history; no
  paid services or third-party license servers.
- **Disadvantages:** manual version bumps for the gitleaks binary in CI (version + checksum).
- **Consequences:** maintainer also enables GitHub Secret Scanning + Push Protection as a
  second layer (see [SECURITY.md](../SECURITY.md)).

## ADR-004 — Runtime dependencies added per phase

- **Date:** 2026-12-12 · **Status:** Accepted
- **Decision:** Phase 00 installs dev tools only. OpenCV, NumPy and Matplotlib are added in
  Phase 01 when first used; each later dependency is justified by an ADR.
- **Reasons:** minimal attack surface and install time; every dependency has a visible reason.
- **Update (Phase 01):** only `opencv-python` and `numpy` were needed; Matplotlib is deferred
  until a phase needs figures. `opencv-python` (with GUI) chosen over `-headless` for `cv2.imshow`;
  revisit in Phase 14 if it conflicts with PySide6.

## ADR-005 — No teaching workflow

- **Date:** 2026-12-12 · **Status:** Accepted (maintainer decision)
- **Decision:** Drop the educational objective. No theory lessons, exercises, knowledge checks or
  new learning notes. Each phase is implemented end to end, then stops at the approval gate.
- **Consequences:** `docs/LEARNING.md` and `docs/learning-notes/` are frozen (kept as history).
  One phase at a time and the approval gate are unchanged.
