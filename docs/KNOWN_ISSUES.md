# Known Issues

| ID | Priority | Type | Description | Related task |
|----|----------|------|-------------|--------------|
| KI-001 | Low | Compatibility | Python 3.11 is declared supported (`requires-python >= 3.11`) but only 3.12 is tested locally and in CI. | — |
| KI-002 | Low | Tech debt | No dependency lock file; installs use lower bounds, so versions may drift (ADR-002). | — |
| KI-003 | Low | Maintenance | Gitleaks version and SHA-256 in CI are updated manually; Dependabot does not track them. | — |
| KI-004 | Medium | Blocked | CI jobs not started: GitHub account locked due to a billing issue (run on 2026-12-12). Workflow itself unverified. Workflow **disabled** on GitHub until the maintainer re-enables it (`gh workflow enable security`). | T-011 |
