# Segmentation: lighting comparison (Phase 03)

Module: `visionqc.segmentation`. Reproduce with `python examples/segmentation_demo.py`.

## Setup

- Synthetic 320x240 BGR scene, background gray 30, with a red disc (r = 45), a green
  rectangle (81x121) and a small light disc (r = 15). Ground-truth masks are drawn with the same
  primitives, so they are exact.
- Lighting is a multiplicative field applied to the scene, then Gaussian noise (sigma 5, seed 0):
  even (1.0), dim (x0.4), bright (x1.6, saturates the light disc), horizontal gradient
  0.3 → 1.3, spotlight (1.3 at center → 0.4 at corners).
- Extra case "isoluminant bg": even light, background gray 88, which is the red disc's own
  gray level (0.299·200 + 0.587·40 + 0.114·40 ≈ 88).
- Score: IoU of each mask against the truth. Gray methods target all three objects;
  `hsv_range` targets the red disc only (hue 170 → 10 wrapping, S >= 80, V >= 40).

| Method | Parameters |
|--------|-----------|
| fixed 127 | `threshold(img, 127)` |
| otsu | `otsu(img)` |
| adaptive | `adaptive(img, block_size=101, c=-8)` (Gaussian-weighted mean) |
| adaptive + close/open | the above, then `closing(ksize=7)`, `opening(ksize=5)` |
| json pipeline | `examples/segmentation.json`: gray → Gaussian 5 → Otsu → opening 5 |
| hsv red | `hsv_range(img, [170, 80, 40], [10, 255, 255])` |

## Results

Measured 2026-12-12, Windows 11, Python 3.12.10, OpenCV 5.1.0, NumPy 2.5.5.
Single seeded synthetic run; these numbers describe this scene only, not real parts.

| Lighting | fixed 127 | otsu | adaptive | adaptive + close/open | json pipeline | hsv red |
|----------|-----------|------|----------|-----------------------|---------------|---------|
| even | 0.618 | 1.000 | 0.729 | 0.863 | 0.981 | 0.934 |
| dim (x0.4) | 0.000 | 0.957 | 0.470 | 0.692 | 0.982 | 1.000 |
| bright (x1.6) | 0.627 | 1.000 | 0.772 | 0.844 | 0.981 | 0.971 |
| gradient 0.3–1.3 | 0.304 | 0.623 | 0.636 | 0.793 | 0.619 | 0.964 |
| spotlight | 0.546 | 0.893 | 0.748 | 0.911 | 0.891 | 0.984 |
| isoluminant bg | 0.620 | 0.623 | 0.365 | 0.470 | 0.619 | 1.000 |

## Observations

- **Fixed threshold** works only when the chosen value happens to sit between background and
  object levels. It misses the red disc (gray 88) under every lighting case and loses everything
  under dim light.
- **Otsu** adapts to global brightness changes (even, dim, bright ≈ 0.96–1.00) but uses one
  value for the whole image. Under the gradient, the dark left side drops the red disc
  (0.623). With a multimodal histogram it can put the threshold exactly on an object's level:
  on a gray-60 background Otsu chose 88 and, because the comparison is `>`, dropped the red
  disc (found while building this experiment).
- **Adaptive** compares each pixel with its neighbourhood, so it handles the gradient better
  than global methods, but objects close to the block size (here 90–121 px vs block 101) lose
  their interiors. Closing/opening recovers part of it (best gray result under gradient 0.793 and
  spotlight 0.911) but does not fill large holes.
- **Preprocessing + Otsu + opening** (json pipeline) is slightly below plain Otsu on even light
  (0.981 vs 1.000): opening with an ellipse kernel rounds rectangle corners and trims 1-pixel
  tips of rasterized discs. Blurring removes noise specks.
- **HSV** is the most stable across lighting for a colored object because hue and saturation
  change little when light is scaled. It is also the only method that finds the red disc on
  the isoluminant background, where every gray method fails. Its weakness: dark, noisy pixels
  have unstable hue and saturation, so the background produces speckle (0.934 under even light;
  the speckle disappears under dim light because the background falls below V = 40).
- No method is best everywhere. Method and parameters must be chosen per product and lighting
  setup, which is why they are configured as data (ADR-006, ADR-007).

## Limitations

- Synthetic scene with flat-colored objects, Gaussian noise and smooth lighting fields; no
  shadows, specular reflections, texture or real optics. Parameters were set by hand on this
  scene, not tuned on a validation set.
- Results are not a benchmark and are not recorded in [BENCHMARKS.md](../BENCHMARKS.md).
