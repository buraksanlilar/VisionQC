# Geometric measurement (Phase 05)

Module: `visionqc.measurement`. Reproduce with `python examples/measurement_demo.py`.
All values are pixels; conversion to millimetres needs calibration (Phase 06).

## Conventions

- Coordinates: OpenCV pixel-index convention, pixel `(i, j)` centred at `(x=j, y=i)`, y down.
- Angles: degrees in `[0, 180)`, counter-clockwise **as seen on screen**, from the +x axis.
  This replaces the `minAreaRect` angle convention noted in Phase 04.

## Estimators

| Quantity | Estimator | Notes |
|----------|-----------|-------|
| area | pixel count of the object's 8-connected component | holes and islands excluded (resolves KI-011) |
| center | centre of mass of those pixels | |
| perimeter | `arcLength(approxPolyDP(contour, 1 px))` | raw `arcLength` of the pixel chain overestimates by up to ~7 % depending on orientation (exploratory check during development); the 1 px simplification removes the staircase |
| length / width | sides of `minAreaRect` on boundary pixel centres | about 1 px short on axis-aligned edges |
| angle | principal axis from second-order pixel moments | undefined for discs and squares |
| circularity | `4π·area / perimeter²` | slightly > 1 for small objects |
| convex area / solidity | hull of the outer contour; contour area / hull area | holes do not affect it; convex shapes give ≈ 0.98–0.99 because the pixel contour is not perfectly convex |
| vertices | `approxPolyDP` at 2 % of the perimeter | used by `classify_shape` |
| distance | Euclidean distance of centres | edge-to-edge clearance is not implemented |

`classify_shape` rules, in order: solidity < 0.95 → `other`; 3 vertices → `triangle`;
4 vertices → `square` (aspect ≤ 1.15) or `rectangle`; circularity ≥ 0.85 and aspect ≤ 1.15 →
`circle`; more than 4 vertices and aspect > 1.15 → `ellipse`; else `other`.

## Synthetic ground truth

`visionqc.synthetic` renders continuous shapes (sub-pixel centres, any rotation) at 8x
supersampling; a pixel is foreground when at least half covered. True area, perimeter, sides,
angle and centre are therefore analytic (ellipse perimeter: Ramanujan's approximation). Centres
are placed off the pixel grid so no edge falls exactly on a pixel boundary (that would tie at 50 %
coverage and add a row of pixels).

## Results

Measured 2026-12-12, Windows 11, Python 3.12.10, OpenCV 5.1.0, NumPy 2.5.5.

Errors vs analytic values (area/perimeter relative; length, width, centre in px; angle in deg):

| Shape | area % | perimeter % | length px | width px | angle deg | centre px | class |
|-------|--------|-------------|-----------|----------|-----------|-----------|-------|
| rectangle 140x50 @0° | +0.00 | −1.05 | −1.00 | −1.00 | +0.00 | 0.224 | rectangle ✔ |
| rectangle 140x50 @33° | +0.20 | −1.10 | +0.10 | +0.06 | +0.01 | 0.049 | rectangle ✔ |
| square 70 @20° | +0.39 | −1.69 | +0.14 | +0.06 | – | 0.016 | square ✔ |
| disc r45 | +0.18 | −0.47 | −1.00 | −1.00 | – | 0.029 | circle ✔ |
| ellipse 70x30 @125° | +0.34 | −0.41 | −0.22 | −0.09 | +0.03 | 0.027 | ellipse ✔ |
| triangle | +0.44 | −1.36 | – | – | – | 0.057 | triangle ✔ |

Centre distance rectangle@0° ↔ rectangle@33°: measured 219.978 px, true 220.136 px.

Disc error vs radius:

| radius px | area % | perimeter % | circularity |
|-----------|--------|-------------|-------------|
| 5 | +4.41 | −4.96 | 1.156 |
| 10 | +1.86 | −3.05 | 1.084 |
| 20 | +0.67 | −1.61 | 1.040 |
| 40 | +0.25 | −0.74 | 1.018 |
| 80 | +0.07 | −0.26 | 1.006 |

Test tolerances (`tests/test_measurement.py`, shapes ≥ 20 px radius / 60 px side): area ±1 %,
perimeter ±2 %, length/width ±1.2 px, angle ±0.5°, centre ±0.3 px.

## Observations

- Errors fall with object size; below ~10 px radius, area (+2–4 %) and perimeter (−3–5 %) are
  biased and circularity exceeds 1. The perimeter runs through boundary pixel centres, half a
  pixel inside the true edge, which matters most for small objects.
- Axis-aligned edges quantize to whole pixels: the rectangle at 0° has a 0.22 px centre error
  because its edge covering 80 % of a pixel row includes the whole row.
- Moment-based angles are accurate (≤ 0.03° here) for elongated shapes.

## Limitations

- Binary masks only (no sub-pixel edge localisation); accuracy is bounded by the pixel grid.
- Synthetic, noise-free masks; on real images segmentation errors dominate these figures.
- Pixel units only until calibration (Phase 06).
