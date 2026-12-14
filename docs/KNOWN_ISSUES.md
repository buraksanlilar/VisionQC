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
| KI-011 | Low | Resolved (Phase 05) | `DetectedObject.area` is contour polygon area (20x30 filled rectangle → 551), kept for filtering. Use `measurement.Measurement.area` (pixel count, holes excluded) for measurement. | T-0401, T-0502 |
| KI-012 | Low | Limitation | Measurement bias on small objects: disc r=5 area +4.4 %, perimeter −5.0 %, circularity 1.156 (>1). `length`/`width` are ~1 px short on axis-aligned edges. Binary masks only, no sub-pixel edges. | T-0502 |
| KI-013 | Medium | Untested | Calibration and millimetre measurement evaluated on synthetic views only (exact OpenCV distortion model, planar board, no defocus/vignetting). No real camera calibrated. | T-0603 |
| KI-014 | Low | Limitation | Distortion coefficients are weakly constrained when the board does not reach the image corners: k2 0.087–0.113 vs 0.080 in the demo; with few central views a free k3 went to −0.71 (default now fixes k3). | T-0602 |
| KI-015 | Low | Limitation | Millimetre results are valid only on the rectified board plane (object height → parallax); `pixels_per_unit` assumes a head-on, undistorted view. Corner order is unique only for patterns with odd `columns + rows`. | T-0602 |
| KI-016 | Medium | Limitation | Template matching has no rotation/scale search: score falls below 0.95 beyond about ±4° or ±5 % scale. A component turned 180° still scores 0.951 and pin-less dark blocks 0.923, so the threshold margin is < 0.05. | T-0703 |
| KI-017 | Low | Limitation | Parabola sub-pixel refinement of template matches has a ~0.1 px bias (synthetic, noise-free). | T-0702 |
| KI-018 | Low | Limitation | Registration is a single homography (planar scenes): tall parts, parallax and lens distortion are not modelled. ORB corner errors 1–4 px; SIFT coarse (2–10 px) in 4/8 trials at 0.5x scale. Evaluated on synthetic boards only. | T-0803 |
| KI-019 | Medium | Limitation | Golden-sample `tolerance` method (default) misses changes on features ≤ ~3 px wide: trace opens 9/20 at threshold 20 (absdiff at 25: 16/20). absdiff/SSIM thresholds rely on `min_area` to suppress isolated pixels (defect-free max 32 / 93). | T-0903 |
| KI-020 | Medium | Untested | Golden-sample inspection (`visionqc.golden`) evaluated on synthetic boards, defects and captures only (Phase 10 uses its own binary pipeline on DeepPCB, ADR-014); global gain/offset normalisation, single homography (no flex/parallax). | T-0903 |
| KI-021 | Medium | Limitation | `pcb.inspect_pair` misses defects that contain no 4x4 square (a ~3 px deep bite in an 8 px trace is not reported); the eroded-template band shrinks opens/mousebites on thin traces. Test recall: open 0.789, mousebite 0.778. | T-1003 |
| KI-022 | Low | Limitation | Topology classification confuses open → mousebite (72 of 520 matched opens on test), mousebite → pin-hole (37), short → spur (16) when a ≤ 1 px gap or bridge remains. Severity is a class table, not an IPC rule. | T-1002 |
| KI-023 | Medium | Limitation | PCB results come from one public, binarised, pre-aligned bare-board dataset (DeepPCB, partly artificial defects). Translation-only alignment; no assembled boards, no raw camera images. Metrics are P/R/F1 with a reimplemented matching rule, not comparable to published mAP. | T-1003 |
