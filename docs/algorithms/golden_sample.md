# Golden-sample inspection (Phase 09)

Module: `visionqc.golden`; synthetic defects from `visionqc.synthetic.add_defects`.
Configuration: `examples/golden.json`. Reproduce with `python examples/golden_sample_demo.py`
(about 20 s).

## Method

| Step | Function | Notes |
|------|----------|-------|
| Golden sample storage | `save_golden`, `load_golden` | `golden.png` + `golden.json` (size, channels, ROIs), validated on load |
| Alignment | `registration.align` (SIFT, Phase 08) | skipped with `align=False` for pre-registered images |
| Valid area | `inspect` | covered by the aligned image, inside the ROIs (`roi_mask`), `margin` px away from the borders |
| Intensity matching | `normalize_intensity` | global gain/offset matching mean and standard deviation over the valid area |
| Difference map | `difference_map(golden, image, method, sigma)` | `absdiff`, `tolerance` (default) or `ssim`; uint8, higher = more different |
| Defect regions | `extract_defects(difference, threshold, min_area)` | threshold, 5x5 closing, connected components ≥ `min_area` px → `Defect(bbox, area, centroid, score)` |
| Visualisation | `annotate_defects` | heat map (opacity grows with difference) + boxes |
| Configuration | `load_config` | JSON object of `inspect` keyword arguments; unknown keys rejected |

Difference methods (Gaussian smoothing σ = 1 px first):

- `absdiff`: `|image − golden|`.
- `tolerance`: how far each image pixel lies outside the `[min, max]` of the golden sample in
  its 3x3 neighbourhood (grey-level erosion/dilation). Edges moved by less than a pixel stay
  inside that band; a 0.5 px edge shift gives ≤ 2 (absdiff: ≥ 40) in the unit test.
- `ssim`: `(1 − SSIM) · 127.5`, SSIM with a Gaussian window (σ = 1 px).

## Synthetic data

20 PCB-like boards (Phase 08 generator), 640x480. Each board gets one defect of each kind,
with a ground-truth mask (pixels that changed by > 10 grey levels):

| Kind | Synthetic change |
|------|------------------|
| missing | component removed |
| rotated | component turned 180° (only the pin-1 marker moves visibly) |
| shifted | component moved 3–5 px |
| particle | dark disc, radius 2.5–5 px |
| scratch | bright line 1.2 px wide, 20–60 px long |
| open | 5 px gap cut into a trace (trace 2–4 px wide, contrast 45 grey levels) |

Captures of the defective board and of the defect-free golden board: rotation ±6°, scale
0.97–1.03, shift ±15 px, small perspective, blur 0.6 px, gain 0.8–1.15, offset ±10, noise σ = 3.
A defect counts as found when a region's box overlaps its truth mask dilated by 3 px. Seed 9.

## Results

Measured 2026-12-14, Windows 11, Python 3.12.10, OpenCV 5.1.0, NumPy 2.5.5; `min_area` 12,
`margin` 6, σ 1.

**1. Threshold sweep** (found per kind out of 20; false regions on the 20 defective boards;
defect-free boards with at least one region out of 20)

| Method | Thr | missing | rotated | shifted | particle | scratch | open | recall | false regions | clean flagged |
|--------|-----|---------|---------|---------|----------|---------|------|--------|---------------|---------------|
| absdiff | 25 | 20 | 20 | 20 | 20 | 20 | 16 | 0.967 | 0 | 0 |
| absdiff | 30 | 20 | 20 | 20 | 20 | 20 | 9 | 0.908 | 0 | 0 |
| absdiff | 35 | 20 | 20 | 20 | 20 | 20 | 1 | 0.842 | 0 | 0 |
| absdiff | 40 | 20 | 20 | 20 | 20 | 20 | 0 | 0.833 | 0 | 0 |
| absdiff | 50 | 20 | 20 | 20 | 20 | 1 | 0 | 0.675 | 0 | 0 |
| absdiff | 60 | 20 | 20 | 20 | 19 | 0 | 0 | 0.658 | 0 | 0 |
| tolerance | 10 | 20 | 20 | 20 | 20 | 20 | 17 | 0.975 | 213 | 3 |
| tolerance | 12 | 20 | 20 | 20 | 20 | 20 | 12 | 0.933 | 52 | 0 |
| tolerance | 15 | 20 | 20 | 20 | 20 | 20 | 9 | 0.908 | 0 | 0 |
| **tolerance** | **20** | 20 | 20 | 20 | 20 | 20 | 9 | 0.908 | 0 | 0 |
| tolerance | 25 | 20 | 20 | 20 | 20 | 20 | 2 | 0.850 | 0 | 0 |
| tolerance | 30 | 20 | 20 | 20 | 20 | 20 | 0 | 0.833 | 0 | 0 |
| tolerance | 40 | 20 | 20 | 20 | 20 | 19 | 0 | 0.825 | 0 | 0 |
| ssim | 60 | 20 | 20 | 20 | 20 | 20 | 18 | 0.983 | 24 | 16 |
| ssim | 80 | 20 | 20 | 20 | 20 | 20 | 17 | 0.975 | 1 | 0 |
| ssim | 100 | 20 | 20 | 20 | 20 | 20 | 2 | 0.850 | 0 | 0 |
| ssim | 110 | 20 | 20 | 20 | 20 | 20 | 0 | 0.833 | 0 | 0 |
| ssim | 120 | 20 | 20 | 20 | 9 | 1 | 0 | 0.583 | 0 | 0 |
| ssim | 140 | 5 | 0 | 20 | 2 | 0 | 0 | 0.225 | 0 | 0 |

Maximum pixel difference on the defect-free captures (min / median / max over 20 boards):
absdiff 26 / 31 / 32, tolerance 9 / 10 / 11, ssim 66 / 81 / 93.

**2. Localisation** at the configured setting (tolerance, threshold 20)

| Kind | found | regions per defect | box IoU mean | box IoU min | centre error px |
|------|-------|--------------------|--------------|-------------|-----------------|
| missing | 20 | 1.00 | 0.939 | 0.902 | 0.40 |
| rotated | 20 | 2.00 | 0.964 | 0.895 | 0.41 |
| shifted | 20 | 1.45 | 0.942 | 0.910 | 0.87 |
| particle | 20 | 1.00 | 0.779 | 0.605 | 0.55 |
| scratch | 20 | 1.10 | 0.919 | 0.632 | 0.73 |
| open | 9 | 1.00 | 0.508 | 0.417 | 0.51 |

Box IoU compares the union of the matched regions' boxes with the truth mask's box.
`inspect` took about 63–64 ms per board including SIFT alignment (indicative, one machine).

## Observations

- **Thresholds work at region level, not pixel level.** absdiff at 25 and ssim at 80 flagged
  no defect-free board although single pixels on those boards reached 32 and 93: isolated
  pixels are removed by `min_area`. This margin depends on `min_area` and on the noise level.
  The tolerance method stays at ≤ 11 per pixel, so threshold 20 leaves a pixel-level margin of 9.
- **Tolerance hides small changes on thin features.** On thin traces (2–3 px) every golden
  pixel's 3x3 neighbourhood already contains the background level, so a gap in the trace lies
  inside the band. In a separate check on unaligned, noise-free images (25 boards), the
  tolerance method found none of 5 opens with a 4 px truth mask height and 4 of 6 with a
  5 px height, but every open with a ≥ 6 px height. absdiff found all of them. This is why
  absdiff at 25 finds more opens (16/20) than tolerance at 20 (9/20).
- The configured default (tolerance, 20) was chosen for its pixel-level margin on defect-free
  boards (0 false regions, 0 flagged boards at 15–40), accepting the open misses. A product
  with thin-trace defects would need absdiff/ssim with tuned `min_area`, or both methods.
- A 180° rotation is found by every method (the marker moves), but it appears as 2 regions
  (old and new marker position).
- ssim is the most sensitive to faint, extended changes (opens 17/20 at 80) but has the
  largest response on defect-free texture (up to 93).

## Limitations

- Synthetic boards, defects and captures only; no real PCB images yet (Phase 10).
- Global gain/offset normalisation: uneven illumination changes are not modelled.
- One homography per board: warped or flexing boards and tall components (parallax) are not
  handled. Registration failures raise an error rather than producing a result.
- Defects are regions, not classified; classification and severity are Phase 10/12.
- Results depend on the generator's contrast choices (e.g. trace contrast 45 levels).
