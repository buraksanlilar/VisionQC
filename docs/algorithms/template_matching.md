# Template matching (Phase 07)

Module: `visionqc.matching`; synthetic component in `visionqc.synthetic.draw_component`.
Reproduce with `python examples/template_matching_demo.py`.

## Method

| Step | Function | Notes |
|------|----------|-------|
| Score map | `match_template(image, template, method)` | `cv2.matchTemplate`; `ccoeff_normed` (default), `ccorr_normed`, `sqdiff_normed` returned as `1 − sqdiff` so higher is always better |
| Candidates | `find_matches` | local maxima (3x3) with score ≥ threshold |
| Non-maximum suppression | `find_matches` | `cv2.dnn.NMSBoxes` on template-sized boxes, IoU > `max_overlap` (0.3) dropped |
| Sub-pixel position | `find_matches` | parabola through the peak and its two neighbours per axis |
| Output | `Match(x, y, width, height, score)` | top-left of the template window; `center` property |
| Evaluation helpers | `box_iou`, `annotate_matches` | |

There is no rotation or scale search: the template must appear at its own size and
orientation (see sensitivity below).

## Synthetic data

`draw_component` paints an IC-like part (dark 40x24 px body, four bright pins per long side,
pin-1 marker) with anti-aliasing (pixel coverage at 8x supersampling), so sub-pixel positions
are exact. The template is the same component on a plain background (50x48 px), both blurred
by 0.7 px. Boards: 480x360, six components at random positions, distractors per board (three
pin-less dark blocks of body size, three bright pads, three dark discs, four traces), a
horizontal illumination gradient 0.85–1.15 and Gaussian noise σ = 3. 30 boards, seed 7.

A detection is correct when its centre lies within 3 px of a not-yet-matched true centre
(greedy, best score first).

## Results

Measured 2026-12-14, Windows 11, Python 3.12.10, OpenCV 5.1.0, NumPy 2.5.5.

**1. Threshold sweep** (180 components)

| Threshold | TP | FP | FN | Precision | Recall | Location error mean / max px |
|-----------|----|----|----|-----------|--------|------------------------------|
| 0.80 | 180 | 90 | 0 | 0.667 | 1.000 | 0.092 / 0.179 |
| 0.85 | 180 | 90 | 0 | 0.667 | 1.000 | 0.092 / 0.179 |
| 0.90 | 180 | 87 | 0 | 0.674 | 1.000 | 0.092 / 0.179 |
| 0.95 | 180 | 0 | 0 | 1.000 | 1.000 | 0.092 / 0.179 |
| 0.97 | 180 | 0 | 0 | 1.000 | 1.000 | 0.092 / 0.179 |

True-match scores: min 0.971, median 0.990. Best score away from a component: 0.923 (the
pin-less dark blocks). `find_matches` took 5.6–15.1 ms per board on average across two runs
(not a benchmark: single machine, no warm-up control).

**2. Rotation** (peak score near the true position, no noise)

| Angle | 0° | 1° | 2° | 3° | 5° | 7° | 10° | 15° | 20° | 30° | 45° | 90° | 180° |
|-------|----|----|----|----|----|----|-----|-----|-----|-----|-----|-----|------|
| Score | 0.986 | 0.986 | 0.980 | 0.967 | 0.930 | 0.883 | 0.805 | 0.723 | 0.662 | 0.581 | 0.466 | 0.232 | 0.951 |

**3. Scale**

| Scale | 0.80 | 0.90 | 0.95 | 0.97 | 1.00 | 1.03 | 1.05 | 1.10 | 1.20 |
|-------|------|------|------|------|------|------|------|------|------|
| Score | 0.685 | 0.877 | 0.960 | 0.975 | 0.986 | 0.977 | 0.962 | 0.891 | 0.715 |

**4. Lighting** (score at the true position)

| Case | ccoeff_normed | ccorr_normed | 1 − sqdiff_normed |
|------|---------------|--------------|-------------------|
| unchanged | 0.986 | 0.997 | 0.995 |
| gain 0.6 | 0.986 | 0.997 | 0.731 |
| gain 0.6 + offset 40 | 0.986 | 0.987 | 0.964 |
| gradient 0.6–1.4 across the patch | 0.961 | 0.993 | 0.985 |
| plain background (no component) | undefined | 0.905 | 0.787 |

**5. Noise** (single component, 10 seeds each)

| σ | 0 | 5 | 10 | 20 | 40 |
|---|---|---|----|----|----|
| Score | 0.986 | 0.982 | 0.969 | 0.921 | 0.788 |
| Location error mean / max px | 0.115 / 0.115 | 0.118 / 0.127 | 0.116 / 0.137 | 0.120 / 0.194 | 0.152 / 0.232 |

## Observations

- The threshold is the whole decision: at 0.95 the boards were separated perfectly, but the
  margin between the weakest true match (0.971) and the pin-less block (0.923) is < 0.05. The
  large dark body dominates the correlation; pins contribute little.
- A component turned by 180° still scores 0.951 (only the small pin-1 marker differs), which is
  above the chosen threshold: template matching alone cannot verify orientation here.
  Phase 09 compares against a golden sample instead.
- Usable range for a 0.95 threshold: about ±4° rotation and ±5 % scale. Larger variation needs
  a rotation/scale search or feature-based registration (Phase 08).
- `ccoeff_normed` is invariant to gain and offset; `ccorr_normed` scores a plain background at
  0.905 (little contrast between match and non-match), and `sqdiff_normed` breaks under gain.
- Parabola sub-pixel refinement leaves a ~0.1 px bias (0.115 px at σ = 0 for a fixed offset);
  noise up to σ = 20 hardly changes the location.

## Limitations

- Synthetic, rendered component; real parts vary in print, reflections and solder.
- One template, one scale, one orientation; no masks for background inside the template window.
- Timings are indicative only (Phase 19 handles benchmarks).
