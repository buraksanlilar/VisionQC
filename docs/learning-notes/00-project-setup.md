# 00 — Project Setup Fundamentals

Phase 00 reference notes. Topics: virtual environments, dependency management, project layout,
Git workflow, modular architecture, secret scanning.

## 1. Virtual environments

**Problem:** every Python project needs its own library versions. Installing everything into the
system Python means project A's `numpy 2.x` breaks project B that needs `numpy 1.x`.

**Idea:** a virtual environment (`.venv/`) is a folder containing a link to a base interpreter
plus its own `site-packages`. When activated, `python` and `pip` point into that folder.

```powershell
py -3.12 -m venv .venv          # create (uses Python 3.12)
.\.venv\Scripts\Activate.ps1    # activate (PowerShell) — prompt shows (.venv)
python -c "import sys; print(sys.prefix)"   # verify: path ends in .venv
deactivate
```

- `.venv/` is never committed: it is machine-specific and rebuildable from `pyproject.toml`.
- If activation is blocked: `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`, or call
  `.\.venv\Scripts\python.exe` directly.
- **Common mistake:** running `pip install` without the venv active → package goes to the
  global Python. Use `python -m pip ...` to be sure pip matches the active `python`.

## 2. Dependency management

`pyproject.toml` is the single source of project metadata (PEP 621):

- `dependencies` — needed at runtime by users (empty in Phase 00).
- `optional-dependencies.dev` — tools only developers need (pytest, ruff, pre-commit, pip-audit).
- `pip install -e ".[dev]"` — **editable** install: the package points at `src/`, so code changes
  are visible without reinstalling.

Version specifiers: `>=8` (lower bound, flexible) vs `==8.3.1` (exact, reproducible).
Libraries use lower bounds; applications often add a *lock file* with exact versions.
Trade-off: flexibility vs reproducibility (see ADR-002).

Every dependency is attack surface and maintenance cost → add only when needed.

## 3. Project layout (`src/` layout)

```
src/visionqc/__init__.py   # the package
tests/                     # tests import the *installed* package
```

Why `src/`? With a flat layout, `import visionqc` in tests can silently import the local folder
even if packaging is broken. `src/` forces the installed package to be used, so packaging
errors surface immediately.

## 4. Git workflow

- `git status` → `git diff` → `git add <files>` → `git diff --staged` → `git commit` → `git push`.
- Staging area: lets you choose exactly what goes into a commit. Always review it.
- `.gitignore` prevents *untracked* files from being added. It does **not** remove files
  already tracked: `git rm --cached <file>` is needed for that.
- Short-lived branches (`phase-01/...`), small commits, Conventional Commit messages.
- History is permanent: a secret committed once stays in history even after deletion.

## 5. Modular architecture

Each module has one responsibility (acquisition, preprocessing, segmentation, ...) and a small
interface. Benefits: test parts in isolation, replace one part (e.g. file input → camera)
without touching others, reuse the engine from GUI, scripts and network service.
The key rule in VisionQC: **the vision engine never imports the GUI.**

Over-modularization is also a mistake: abstractions are added when a second real use appears,
not in advance.

## 6. Secret scanning and supply chain

- **Gitleaks** matches known secret patterns (API keys, tokens, private keys) plus entropy.
  Runs in a pre-commit hook (before the secret leaves your machine) and in CI (full history).
- **pre-commit** runs configured checks automatically on `git commit`.
- **pip-audit** compares installed package versions with known vulnerability databases.
- **Pinning to commit SHAs:** a tag like `v7` can be moved to malicious code; a commit SHA cannot.
- **Least privilege:** CI token is read-only (`permissions: contents: read`).

## Interview questions

1. Why use a virtual environment? What exactly does activation change?
2. Difference between `dependencies` and dev dependencies? Between `>=` and `==`?
3. What problem does the `src/` layout prevent?
4. A secret was pushed to a public repo and then deleted in the next commit. Is it safe? What now?
5. Why pin GitHub Actions to commit SHAs instead of tags?
