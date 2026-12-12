# Known Issues

| ID | Priority | Type | Description | Related task |
|----|----------|------|-------------|--------------|
| KI-001 | Low | Compatibility | Python 3.11 is declared supported (`requires-python >= 3.11`) but only 3.12 is tested locally and in CI. | — |
| KI-002 | Low | Tech debt | No dependency lock file; installs use lower bounds, so versions may drift (ADR-002). | — |
| KI-003 | Low | Maintenance | Gitleaks version and SHA-256 in CI are updated manually; Dependabot does not track them. | — |
| KI-004 | Medium | Blocked | CI jobs not started: GitHub account locked due to a billing issue (run on 2026-12-12). Workflow itself unverified. Workflow **disabled** on GitHub until the maintainer re-enables it (`gh workflow enable security`). | T-011 |
| KI-005 | Low | Limitation | Only half-truncated PNG/JPEG files are verified to fail; a JPEG truncated near its end may decode partially (missing rows filled) without an error. | T-0102 |
| KI-006 | Low | Untested | Camera path of `iter_frames`/`video_info` and `show()` not exercised (no camera/display in tests). | T-0104 |
| KI-007 | Low | Limitation | `denoise` (NL-means) does not remove salt-and-pepper noise; in the demo it scored 22.2 dB PSNR vs 33.7 dB for a 3x3 median on mixed noise. Use `median` first for impulse noise. Filter speed not measured. | T-0201 |
| KI-008 | Low | Limitation | `hsv_range` produces speckle on dark, noisy backgrounds (unstable hue/saturation at low V); IoU 0.934 in the even-light experiment. Raise the V lower bound or open the mask. | T-0303 |
| KI-009 | Low | Limitation | Global thresholds (`threshold`, `otsu`) fail under strong illumination gradients (Otsu IoU 0.623); `adaptive` loses interiors of objects near the block size. See `docs/algorithms/segmentation.md`. Segmentation evaluated on synthetic scenes only. | T-0303 |
| KI-010 | Medium | Limitation | Touching or overlapping objects merge into one region and are counted once (demo: 3 discs → 2). No watershed / splitting yet. | T-0403 |
| KI-011 | Low | Limitation | `DetectedObject.area` is contour polygon area through boundary pixel centres (20x30 filled rectangle → 551), not pixel count; holes included. Accurate measurement deferred to Phase 05. | T-0401 |
