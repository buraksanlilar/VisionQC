# Security Policy

VisionQC is a public repository and a local desktop application. This document defines the
security requirements for its development. Each control is marked **Implemented** (verified),
or **Required** (a rule to apply when the related feature is built).

## Reporting a vulnerability

Please do not open a public issue for security problems. Use GitHub's
**Security → Report a vulnerability** (private vulnerability reporting) on this repository.
Expect an initial response within 14 days. This is a hobby/portfolio project; there is no bounty.

## Supported versions

Only the latest commit on `main` is supported. There are no releases yet.

## Secret management — Implemented

- No credentials, API keys, tokens, private keys or `.env` files are committed.
  `.gitignore` excludes common secret files; note that it does **not** protect files that are
  already tracked.
- Example configs use placeholders only. The application is fully local and needs no secrets.
- **Gitleaks** runs as a pre-commit hook and in CI over the full git history (`--redact`).
- `detect-private-key` pre-commit hook blocks committed private keys.

Run a manual scan:

```powershell
pre-commit run gitleaks --all-files      # working tree
pre-commit run --all-files               # all local checks
```

If a secret is ever committed: treat it as compromised, **revoke/rotate it first**, then remove
it from history (e.g. `git filter-repo`) and force-push only after coordination. Deleting the
file in a new commit is not enough.

## GitHub settings (maintainer action)

Enable in **Settings → Code security** (free for public repositories):

- Secret scanning and **Push protection** (blocks pushes containing known secret formats)
- Dependabot alerts and security updates
- Private vulnerability reporting

## Dependency security — Implemented

- Dependencies are added only when a phase needs them, and declared in `pyproject.toml`.
- `pip-audit` checks installed packages against known vulnerabilities (CI, weekly + on push).
- Dependabot opens update PRs for pip and GitHub Actions weekly.
- Third-party GitHub Actions are pinned to full commit SHAs; pre-commit hooks are pinned to
  commit SHAs (`pre-commit autoupdate --freeze`). Workflow token permissions: `contents: read`.
- Third-party risk: every new dependency is justified in [docs/DECISIONS.md](docs/DECISIONS.md).

## Input handling — Required

All images, videos, datasets, model files and network messages are **untrusted**.

- **Image/video files:** check existence, extension and that decoding succeeded
  (`cv2.imread` returns `None` on failure — never assume success). Reject malformed files
  with a clear error instead of crashing.
- **Resource exhaustion:** enforce limits on file size, image dimensions, frame counts and
  folder sizes before processing; avoid loading entire videos into memory.
- **Path traversal:** resolve user/config-supplied paths and verify they stay inside the
  intended base directory; never build paths from untrusted strings without validation.
- **Archives:** validate every member path before extracting (no `..`, no absolute paths,
  no symlinks escaping the target directory). Check total extracted size.

## Models and datasets — Required

- Download only from official sources; verify checksums where published; record source and
  license in [docs/DATASETS.md](docs/DATASETS.md). No automatic large downloads.
- Never unpickle untrusted data. Load PyTorch checkpoints with `torch.load(..., weights_only=True)`;
  prefer `safetensors`/ONNX where supported. Never execute code shipped with datasets/models.
- Restricted datasets and model weights are never committed (`datasets/`, `models/` are ignored).

## Network communication — Required (Phase 18)

- Bind to `127.0.0.1` by default; exposing other interfaces requires explicit configuration.
- Length-prefixed message framing with a maximum message size.
- Strict JSON schema validation of every incoming message; reject unknown commands.
- Connection and read timeouts; limited concurrent connections.
- No remote command execution. Never transmit host information (paths, usernames, env vars).

## Logging — Required

- Log errors with enough context to debug, but never log secrets, full environment variables
  or personal data. Log files live in `logs/` (git-ignored).

## Public documentation

All committed Markdown (including `CLAUDE.md`, progress and handoff notes, benchmark reports
and example configs) must not contain credentials, private file paths, personal identifiers,
private conversations or company information. Review docs before each commit.
