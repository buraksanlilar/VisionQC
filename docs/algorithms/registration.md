# Feature matching and image registration (Phase 08)

Module: `visionqc.registration`; synthetic boards from `visionqc.synthetic.random_board` /
`render_board`. Reproduce with `python examples/registration_demo.py` (about 20 s).

## Method

| Step | Function | Notes |
|------|----------|-------|
| Keypoints + descriptors | `detect_features(image, method, max_features)` | `cv2.ORB_create` (binary) or `cv2.SIFT_create` (float), 2000 features |
| Matching | `match_features(a, b, method, ratio)` | brute force, 2 nearest neighbours, Hamming (ORB) / L2 (SIFT), Lowe ratio test 0.75 |
| Homography | `estimate_homography(...)` | `cv2.findHomography` with RANSAC, 3 px inlier threshold |
| Alignment | `align(image, reference)` | **SIFT by default**; fails with `ValueError` below 10 inliers; warps the image into the reference frame |
| Evaluation | `corner_error(estimated, truth, size)` | mean distance of the four image corners mapped by both homographies |

`corner_error` is measured at the image corners, where homography errors are largest
(extrapolation); errors in the image centre are smaller.

## Synthetic data

`random_board` lays out a PCB-like board (12 traces, 20 pads, 25 vias, 6 text labels, 8 IC-like
components in four orientations); `render_board` draws it anti-aliased at 640x480. Each trial
warps a new board with a random known homography (rotation ±30°, scale 0.8–1.25, perspective
terms ±3·10⁻⁴, shift ±40 px), blurs it by 0.6 px, applies a gain of 0.7–1.2 and adds Gaussian
noise σ = 3. 30 trials, seed 8. The repeated components are a realistic difficulty: identical
parts produce ambiguous matches that the ratio test must reject.

Outcome classes: **accurate** corner error < 2 px, **coarse** 2–10 px, **failed** > 10 px or no
homography. Error statistics include all non-failed runs.

## Results

Measured 2026-12-14, Windows 11, Python 3.12.10, OpenCV 5.1.0, NumPy 2.5.5.

**1. ORB vs SIFT** (30 trials, defaults)

| Method | accurate / coarse / failed | median px | p95 px | max px | keypoints | matches | inliers | time ms |
|--------|----------------------------|-----------|--------|--------|-----------|---------|---------|---------|
| ORB | 24 / 6 / 0 | 0.974 | 3.036 | 4.406 | 1837 | 472 | 424 | 23–28 |
| SIFT | 30 / 0 / 0 | 0.203 | 0.467 | 0.513 | 721 | 213 | 164 | 53–61 |

Times are the mean `align` call (both images' features + matching + RANSAC + warp) over two
runs on one machine; indicative only.

**2. Rotation** (scale 1, 8 boards; counts accurate/coarse/failed, median px)

| Angle | ORB | SIFT |
|-------|-----|------|
| 0° | 8/0/0, 0.066 | 8/0/0, 0.079 |
| 45° | 6/2/0, 1.042 | 8/0/0, 0.301 |
| 90° | 7/1/0, 1.103 | 8/0/0, 0.527 |
| 135° | 3/5/0, 2.591 | 8/0/0, 0.682 |
| 180° | 4/3/1, 1.829 | 8/0/0, 0.678 |

**3. Scale** (no rotation, 8 boards)

| Scale | ORB | SIFT |
|-------|-----|------|
| 0.5 | 0/6/2, 5.522 | 4/4/0, 1.863 |
| 0.67 | 2/6/0, 3.614 | 8/0/0, 0.433 |
| 0.8 | 4/4/0, 2.019 | 8/0/0, 0.401 |
| 1.25 | 8/0/0, 0.605 | 8/0/0, 0.163 |
| 1.5 | 8/0/0, 0.645 | 8/0/0, 0.179 |
| 2.0 | 7/1/0, 1.130 | 8/0/0, 0.227 |

**4. Ratio test** (first 10 trials; counts, mean inlier share of matches, median px)

| Ratio | ORB | SIFT |
|-------|-----|------|
| 0.60 | 8/2/0, 0.96, 0.994 | 10/0/0, 0.87, 0.227 |
| 0.70 | 8/2/0, 0.93, 0.889 | 10/0/0, 0.82, 0.245 |
| 0.75 | 7/3/0, 0.92, 1.030 | 10/0/0, 0.79, 0.246 |
| 0.80 | 7/3/0, 0.89, 1.215 | 10/0/0, 0.74, 0.203 |
| 0.90 | 10/0/0, 0.78, 0.591 | 10/0/0, 0.60, 0.267 |
| 1.00 (off) | 9/1/0, 0.57, 0.677 | 10/0/0, 0.34, 0.264 |

**5. Noise** (first 10 trials, same transforms; counts, median / p95 / max px)

| σ | ORB | SIFT |
|---|-----|------|
| 0 | 9/1/0, 0.650 / 1.805 / 2.249 | 10/0/0, 0.198 / 0.319 / 0.342 |
| 5 | 7/3/0, 1.159 / 2.639 / 2.779 | 10/0/0, 0.160 / 0.391 / 0.403 |
| 10 | 5/5/0, 1.957 / 2.789 / 2.801 | 10/0/0, 0.445 / 0.775 / 0.857 |
| 20 | 7/3/0, 1.413 / 4.277 / 4.468 | 10/0/0, 0.490 / 0.912 / 0.996 |

## Observations

- ORB almost never fails outright, but its accuracy is ~1–4 px at the corners: its keypoints
  come from a coarse image pyramid without sub-pixel refinement. For golden-sample
  comparison, a few pixels of misalignment produce false differences along every edge, hence
  SIFT as default (≤ 1 px everywhere above, about twice the time).
- SIFT handled any rotation and scales 0.67–2.0; at scale 0.5 half the trials became coarse.
- The ratio test removes most ambiguous matches (inlier share 0.34 → 0.79 for SIFT at 0.75),
  but RANSAC copes even without it on these boards; the ratio mainly saves RANSAC iterations
  and protects against boards with more repetition.
- The difference image after alignment still shows the gain change (0.7–1.2): comparison in
  Phase 09 needs intensity normalisation as well as geometry.

## Limitations

- Synthetic, planar scenes transformed by an exact homography; real boards add parallax of
  tall parts, reflections and lens distortion (undistort first, Phase 06).
- No sub-pixel refinement step (e.g. ECC) after the feature homography.
- Timings are indicative only (Phase 19 handles benchmarks).
