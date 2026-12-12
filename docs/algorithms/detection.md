# Object detection and counting (Phase 04)

Module: `visionqc.detection`. Reproduce with `python examples/detection_demo.py --scenes 20`.

## Method

1. Mask from the JSON pipeline `examples/detection.json`: gray → median 3 → Gaussian 5 → Otsu
   → opening 3 → `remove_small(min_area=50)`.
2. `find_objects(mask)`: `cv2.findContours` with `RETR_CCOMP` (outer boundaries + their holes),
   one `DetectedObject` per outer boundary with contour area, axis-aligned box
   (`boundingRect`), rotated box (`minAreaRect`), centroid (contour moments) and hole count.
3. `annotate` draws contours, both boxes, centroids, indices and the total count.

`count_components` (connected components) is an independent count used to cross-check contours
in tests; `remove_small` is the pixel-area speck filter.

## Synthetic evaluation

- 20 random 400x320 scenes (seed 0): a 4x5 grid of 80 px cells, each cell empty with
  probability 0.3, otherwise one of disc, rectangle, rotated rectangle, triangle, washer (disc with
  a hole); half-size 18–29 px, so objects never touch. Object gray 150–229 on background 40.
- Degradation: horizontal illumination gradient x0.75 → x1.15, Gaussian noise sigma 8,
  0.2 % salt and 0.2 % pepper pixels.
- Expected counts come from the generator, so they are exact.

Measured 2026-12-12, Windows 11, Python 3.12.10, OpenCV 5.1.0, NumPy 2.5.5:

| Pipeline | Scenes with exact object count | Scenes with exact hole count |
|----------|-------------------------------|------------------------------|
| `detection.json` (filtered) | 20 / 20 (9–18 objects per scene) | 20 / 20 (1–6 holes per scene) |
| raw Otsu, no filtering | 0 / 20 (200–241 objects detected) | — |

Touching-discs scene (two overlapping discs + one separate): expected 3, detected **2**.

## Observations

- Small-object filtering is what makes counting work here: without it, every salt pixel above
  the Otsu threshold becomes an object (≈ 200 false objects per scene).
- Contour hierarchy gives hole counts for free (washers); an object lying inside another's hole
  is reported separately.
- Touching or overlapping objects form one connected region and are counted as one. Splitting
  them (e.g. distance transform + watershed) is not implemented.
- `area` is the polygon area through boundary pixel centres (a filled 20x30 rectangle → 551, not
  600). It is good enough for filtering; accurate measurement is Phase 05.
- Canny edges are produced for visual comparison only; counting uses filled masks because edge
  contours of a ring or a noisy boundary produce extra or broken contours.

## Limitations

- The scenes are easy on purpose: separated objects, good contrast, flat shading. 20/20 shows
  the method is correct on known inputs, not that it would work on real parts.
- Parameters (`min_area=50`, kernel sizes) were set by hand for this scene scale.
