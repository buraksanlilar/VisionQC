# Camera calibration and perspective correction (Phase 06)

Module: `visionqc.calibration`; synthetic camera in `visionqc.synthetic`
(`chessboard_plane`, `camera_rays`, `render_plane`). Reproduce with
`python examples/calibration_demo.py` (about 20 s).

## Method

| Step | Function | Notes |
|------|----------|-------|
| Board model | `board_points(pattern, square)` | inner corner `(c, r)` at `(c·square, r·square, 0)` |
| Corner detection | `find_corners` | `findChessboardCornersSB` + `CALIB_CB_ACCURACY`; corner order made unique for odd `columns + rows` (corner 0 touches the black outer square) |
| Calibration | `calibrate` | `cv2.calibrateCameraExtended`, model `(k1, k2, p1, p2, k3)`, **k3 fixed to 0 by default**; skips views without a board |
| Undistortion | `undistort`, `undistort_points` | same camera matrix kept (scale unchanged); points iterated to convergence |
| Perspective correction | `perspective_warp` | homography from ≥ 4 point pairs (least squares), `warpPerspective` |
| Scale | `pixels_per_unit` | mean adjacent-corner spacing / square size; valid for head-on or rectified views only |
| Storage | `save_calibration`, `load_calibration` | JSON, validated on load (shape, finite values, 1 MB limit) |

Millimetre measurement on a plane: undistort → detect board corners → `perspective_warp` the
corners onto `board_points · px_per_mm` → measure with `visionqc.measurement` → divide by
`px_per_mm`. The objects must lie on the board plane.

## Synthetic ground truth

`render_plane` traces 3x3 rays per pixel through OpenCV's distortion model
(`cv2.undistortPoints`, iterated to 1e-9) and intersects them with the plane `Z = 0`; the plane
intensity is an analytic function (chessboard, discs, rectangle). True corner positions are
`cv2.projectPoints` of the same camera, true object sizes are the plane geometry. Views get a
0.7 px Gaussian blur and Gaussian noise σ = 2 grey levels.

Camera: 640x480, fx = fy = 800 px, cx = 321.7, cy = 238.4, k1 = −0.25, k2 = 0.08, p1 = 0.001,
p2 = −0.0005, k3 = 0 (image corners are displaced by about 28 px). Board 9x6 inner corners, 20 mm squares.
20 random poses (tilt up to ±35°, distance 320–480 mm, seed 6): 15 for calibration, 5 held out.

## Results

Measured 2026-12-14, Windows 11, Python 3.12.10, OpenCV 5.1.0, NumPy 2.5.5.

**1. Corner detection error vs truth (px, 20 views, 1080 corners)**

| Detector | mean | max | missed |
|----------|------|-----|--------|
| `findChessboardCornersSB` + accuracy flag | 0.033 | 0.263 | 0 |
| `findChessboardCorners` + `cornerSubPix` (5x5) | 0.056 | 0.250 | 0 |

**2. Calibration with 15 views** (fx, fy relative; cx, cy absolute)

| Model | RMS px | fx % | fy % | cx px | cy px | k1 | k2 | k3 |
|-------|--------|------|------|-------|-------|----|----|----|
| k3 fixed (default) | 0.031 | −0.057 | −0.063 | −0.50 | +0.13 | −0.2513 | +0.0951 | 0 |
| k3 free | 0.031 | −0.057 | −0.064 | −0.50 | +0.13 | −0.2510 | +0.0868 | +0.0560 |
| truth | | | | | | −0.2500 | +0.0800 | 0 |

Per-view RMS 0.013–0.058 px.

**3. Holdout views.** A pinhole image of a plane is exactly a homography of the board, so the
RMS residual of the best homography measures remaining distortion.

| View | residual raw px | residual undistorted px | PnP reprojection RMS px |
|------|-----------------|-------------------------|-------------------------|
| 0 | 0.244 | 0.027 | 0.027 |
| 1 | 0.545 | 0.014 | 0.015 |
| 2 | 0.373 | 0.044 | 0.044 |
| 3 | 0.278 | 0.019 | 0.019 |
| 4 | 0.330 | 0.076 | 0.078 |

**4. Number of views** (first n training views, k3 fixed)

| n | RMS px | fx % | fy % | cx px | cy px | k1 | k2 |
|---|--------|------|------|-------|-------|----|----|
| 3 | 0.016 | −0.080 | −0.087 | −0.51 | −0.09 | −0.2519 | +0.1074 |
| 5 | 0.025 | −0.050 | −0.052 | −0.95 | +0.20 | −0.2524 | +0.1016 |
| 8 | 0.024 | −0.088 | −0.093 | −0.45 | +0.34 | −0.2513 | +0.0967 |
| 12 | 0.029 | −0.067 | −0.073 | −0.37 | +0.13 | −0.2535 | +0.1130 |
| 15 | 0.031 | −0.057 | −0.063 | −0.50 | +0.13 | −0.2513 | +0.0951 |

**5. Millimetre measurement** of objects on the board plane, oblique view (rotation 18°, −22°,
4°; ~520 mm away), rectified at 3 px/mm. Errors in mm (disc diameters 30 and 16 mm from area,
rectangle 50x20 mm, distance between disc centres 61.85 mm):

| Method | Ø30 | Ø16 | length 50 | width 20 | distance |
|--------|-----|-----|-----------|----------|----------|
| raw image, one scale from corner spacing | −3.10 | −1.91 | −2.78 | −4.53 | −8.03 |
| rectified, no undistortion | −0.88 | −0.55 | −0.82 | −0.61 | −0.98 |
| undistorted + rectified | +0.05 | −0.01 | +0.16 | +0.15 | −0.00 |

## Observations

- Calibration RMS (0.03 px) is close to the corner detection error; a low RMS does not prove
  correct coefficients: with k3 free, k2/k3 trade off at identical RMS. In the unit-test setup
  (small board near the image centre, 9 views, 320x240) a free k3 went to −0.71 with
  k2 = +0.18 (truth 0 and 0.06) at the same RMS, which is why k3 is fixed by default. Here k3 free stayed plausible (+0.056).
- k2 is the least stable coefficient (0.087–0.113 vs 0.080) because the board rarely reaches the
  image corners where k2 matters; the undistorted holdout residuals stay ≤ 0.08 px anyway.
- Three views already gave fx within 0.1 % in this synthetic setting; more views did not
  improve fx further here. Real setups need more, varied views (pose spread, image corners).
- For measurement, perspective dominates (single-scale errors up to 8 mm); lens distortion adds
  ~1 mm at this distortion level; with both corrected, errors are ≤ 0.16 mm (≤ 0.5 px at 3 px/mm).
- Threshold choice matters at this level: Otsu on the whole rectified image (black squares
  included) chose 135 instead of 152 and shrank every object by ~1 px (≈ 0.3 mm); the demo
  thresholds the measurement region only.

## Limitations

- Synthetic images only: ideal planar board, exact OpenCV distortion model, no vignetting,
  defocus variation, rolling shutter or compression. Real calibration errors will be larger.
- Square-size accuracy of a printed board directly scales all millimetre results.
- Measurement in mm is valid only on the rectified plane; object height above the plane
  causes parallax errors that a homography cannot correct.
- Patterns with even `columns + rows` keep OpenCV's corner order, which may start at either end.
