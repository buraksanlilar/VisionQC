"""Phase 06 demo: calibrate a synthetic camera, undistort, rectify a plane and measure in mm.

A pinhole camera with known intrinsics and barrel distortion views a chessboard from random
poses (``visionqc.synthetic.render_plane``, blur + noise), so every estimate can be compared
with the truth. The demo prints corner-detector accuracy, calibration errors, a holdout check,
the effect of the number of views and of the free ``k3`` term, and a millimetre measurement
of known objects with and without lens and perspective correction.

Usage:
    python examples/calibration_demo.py                     # writes images to a temp dir
    python examples/calibration_demo.py --out results --show
"""

import argparse
import math
import tempfile
from pathlib import Path

import cv2
import numpy as np

from visionqc import calibration as cal
from visionqc import detection as det
from visionqc import measurement as ms
from visionqc import segmentation as seg
from visionqc import synthetic as syn
from visionqc.acquisition import show
from visionqc.preprocessing import side_by_side

SIZE = (480, 640)
K_TRUE = np.array([[800.0, 0, 321.7], [0, 800.0, 238.4], [0, 0, 1]])
D_TRUE = np.array([-0.25, 0.08, 0.001, -0.0005, 0.0])
PATTERN = (9, 6)
SQUARE = 20.0  # mm
SS = 3  # supersampling per pixel side
SEED = 6
N_TRAIN, N_HOLDOUT = 15, 5

# Measurement scene: objects on a white sheet next to the board (plane coordinates, mm).
DISCS = [((235.0, 15.0), 15.0), ((250.0, 75.0), 8.0)]  # centre, radius
RECT = ((240.0, 125.0), 50.0, 20.0, 30.0)  # centre, length, width, angle (deg)
PX_PER_MM = 3.0
SHEET = (-45.0, -45.0, 300.0, 160.0)  # x0, y0, x1, y1 of the rectified area


def degrade(image: np.ndarray, rng: np.random.Generator) -> np.ndarray:
    blurred = cv2.GaussianBlur(image.astype(np.float64), (0, 0), 0.7)
    return np.clip(np.rint(blurred + rng.normal(0, 2.0, image.shape)), 0, 255).astype(np.uint8)


def board_views(rays: np.ndarray, rng: np.random.Generator, count: int) -> list[tuple]:
    """Random poses whose whole board (with margin) stays inside the image."""
    board = syn.chessboard_plane(PATTERN, SQUARE)
    obj = cal.board_points(PATTERN, SQUARE)
    outline = np.array(
        [[-2 * SQUARE, -2 * SQUARE, 0], [PATTERN[0] * SQUARE + SQUARE, -2 * SQUARE, 0],
         [PATTERN[0] * SQUARE + SQUARE, PATTERN[1] * SQUARE + SQUARE, 0],
         [-2 * SQUARE, PATTERN[1] * SQUARE + SQUARE, 0]]
    )  # fmt: skip
    centre = obj.mean(axis=0).astype(np.float64)
    views = []
    while len(views) < count:
        rvec = np.deg2rad(rng.uniform([-35, -35, -20], [35, 35, 20]))
        cam = np.array([rng.uniform(-60, 60), rng.uniform(-45, 45), rng.uniform(320, 480)])
        tvec = cam - cv2.Rodrigues(rvec)[0] @ centre
        corners, _ = cv2.projectPoints(outline, rvec, tvec, K_TRUE, D_TRUE)
        c = corners.reshape(-1, 2)
        if c.min() < 5 or (c[:, 0] > SIZE[1] - 5).any() or (c[:, 1] > SIZE[0] - 5).any():
            continue
        image = degrade(syn.render_plane(board, rays, rvec, tvec, SS), rng)
        truth, _ = cv2.projectPoints(obj, rvec, tvec, K_TRUE, D_TRUE)
        views.append((image, truth.reshape(-1, 2), rvec, tvec))
    return views


def corner_error(found: np.ndarray, truth: np.ndarray) -> np.ndarray:
    """Per-corner error; the classic detector may number corners from the opposite end."""
    a = np.linalg.norm(found - truth, axis=1)
    b = np.linalg.norm(found[::-1] - truth, axis=1)
    return a if a.mean() <= b.mean() else b


def classic_corners(image: np.ndarray) -> np.ndarray | None:
    found, c = cv2.findChessboardCorners(image, PATTERN)
    if not found:
        return None
    criteria = (cv2.TERM_CRITERIA_COUNT | cv2.TERM_CRITERIA_EPS, 40, 1e-4)
    return cv2.cornerSubPix(image, c, (5, 5), (-1, -1), criteria).reshape(-1, 2)


def intrinsics_row(name: str, c: cal.Calibration) -> str:
    k, d = c.camera_matrix, c.dist_coeffs
    fx = (k[0, 0] / K_TRUE[0, 0] - 1) * 100
    fy = (k[1, 1] / K_TRUE[1, 1] - 1) * 100
    dcx, dcy = k[0, 2] - K_TRUE[0, 2], k[1, 2] - K_TRUE[1, 2]
    return (f"{name:18s} {c.rms:6.3f} {fx:+7.3f} {fy:+7.3f} {dcx:+6.2f} {dcy:+6.2f}  "
            f"k1={d[0]:+.4f} k2={d[1]:+.4f} k3={d[4]:+.4f}")  # fmt: skip


def homography_residual(points: np.ndarray) -> float:
    """RMS distance (px) of points from the best homography of the board plane.

    A pinhole view of a plane is exactly a homography; distortion makes it non-linear.
    """
    obj = cal.board_points(PATTERN, SQUARE)[:, :2]
    h, _ = cv2.findHomography(obj, points, 0)
    proj = cv2.perspectiveTransform(obj.reshape(-1, 1, 2).astype(np.float64), h).reshape(-1, 2)
    return float(np.sqrt(((proj - points) ** 2).sum(axis=1).mean()))


def scene_plane(x: np.ndarray, y: np.ndarray) -> np.ndarray:
    """White sheet with the board and three dark objects, on a light-gray table."""
    board = syn.chessboard_plane(PATTERN, SQUARE)(x, y)
    x0, y0, x1, y1 = SHEET
    sheet = (x >= x0) & (x < x1) & (y >= y0) & (y < y1)
    out = np.where(sheet, np.where(board == 0, 0.0, 255.0), 190.0)
    dark = np.zeros_like(x, dtype=bool)
    for (cx, cy), r in DISCS:
        dark |= (x - cx) ** 2 + (y - cy) ** 2 <= r * r
    (cx, cy), length, width, angle = RECT
    a = math.radians(angle)
    u = (x - cx) * math.cos(a) - (y - cy) * math.sin(a)  # along length (screen CCW, y down)
    v = (x - cx) * math.sin(a) + (y - cy) * math.cos(a)
    dark |= (np.abs(u) <= length / 2) & (np.abs(v) <= width / 2)
    return np.where(dark, 40.0, out)


def measure_objects(image: np.ndarray, x_min: float, scale: float):
    """Segment dark objects right of ``x_min`` (px); ``scale`` is px/mm.

    Otsu runs on that region only: on the whole image the black board squares pull the
    threshold down (135 vs 152 here), which shrinks the objects by about 1 px.
    """
    x = int(x_min)
    mask = np.zeros(image.shape[:2], np.uint8)
    mask[:, x:] = seg.otsu(image[:, x:], inverse=True)
    mask = det.remove_small(mask, 50)
    h, w = mask.shape
    # The table around the sheet reaches the image border (or the ROI edge); objects do not.
    objects = [
        o
        for o in det.find_objects(mask)
        if o.bbox[0] > x and o.bbox[1] > 0 and sum(o.bbox[::2]) < w and sum(o.bbox[1::2]) < h
    ]
    mask = np.zeros_like(mask)
    cv2.drawContours(mask, [o.contour for o in objects], -1, 255, -1)
    return objects, ms.measure(mask, objects), scale


def report_objects(title: str, results, to_mm) -> None:
    objects, meas, scale = results
    if len(meas) != 3:
        print(f"  {title:34s} expected 3 objects, found {len(meas)}")
        return
    meas = sorted(meas, key=lambda m: m.center[1])  # disc r15, disc r8, rectangle (top->down)
    d0 = 2 * math.sqrt(meas[0].area / math.pi) / scale
    d1 = 2 * math.sqrt(meas[1].area / math.pi) / scale
    length, width = meas[2].length / scale, meas[2].width / scale
    centres = [to_mm(m.center) for m in meas[:2]]
    dist = math.dist(*centres)
    true_dist = math.dist(DISCS[0][0], DISCS[1][0])
    print(f"  {title:34s} {d0 - 30:+6.2f} {d1 - 16:+6.2f} {length - RECT[1]:+6.2f} "
          f"{width - RECT[2]:+6.2f} {dist - true_dist:+6.2f}")  # fmt: skip


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", type=Path, help="output folder (default: temp dir)")
    parser.add_argument("--show", action="store_true", help="display the result image")
    args = parser.parse_args()

    rng = np.random.default_rng(SEED)
    rays = syn.camera_rays(K_TRUE, D_TRUE, SIZE, SS)
    views = board_views(rays, rng, N_TRAIN + N_HOLDOUT)
    train, holdout = views[:N_TRAIN], views[N_TRAIN:]
    print(f"Camera: {SIZE[1]}x{SIZE[0]}, f=800 px, k1={D_TRUE[0]}, k2={D_TRUE[1]}; "
          f"board {PATTERN} inner corners, {SQUARE:.0f} mm; blur 0.7 px, noise 2 DN; "
          f"{N_TRAIN} train + {N_HOLDOUT} holdout views (seed {SEED})\n")  # fmt: skip

    print("1. Corner detection error vs truth (px, all views):")
    for name, fn in (("findChessboardCornersSB", lambda im: cal.find_corners(im, PATTERN)),
                     ("findChessboardCorners+cornerSubPix", classic_corners)):  # fmt: skip
        errs, missed = [], 0
        for image, truth, _, _ in views:
            found = fn(image)
            if found is None:
                missed += 1
            else:
                errs.append(corner_error(found, truth))
        e = np.concatenate(errs)
        print(f"  {name:36s} mean {e.mean():.3f}  max {e.max():.3f}  missed {missed}")

    print("\n2. Calibration (rms px; fx, fy %; cx, cy px) vs truth:")
    print(f"  {'':18s} {'rms':>6s} {'fx%':>7s} {'fy%':>7s} {'cx':>6s} {'cy':>6s}")
    images = [v[0] for v in train]
    result = cal.calibrate(images, PATTERN, SQUARE)
    print("  " + intrinsics_row("k3 fixed (default)", result))
    print("  " + intrinsics_row("k3 free", cal.calibrate(images, PATTERN, SQUARE, flags=0)))
    print(f"  {'truth':18s} {'':6s} {'':7s} {'':7s} {'':6s} {'':6s}  "
          f"k1={D_TRUE[0]:+.4f} k2={D_TRUE[1]:+.4f} k3={D_TRUE[4]:+.4f}")  # fmt: skip
    print(f"  per-view rms: min {min(result.per_view_errors):.3f}, "
          f"max {max(result.per_view_errors):.3f}")  # fmt: skip

    print("\n3. Holdout views (not used for calibration):")
    print("  view  board-to-homography residual px (raw -> undistorted)  PnP reprojection rms px")
    obj = cal.board_points(PATTERN, SQUARE)
    for i, (image, _, _, _) in enumerate(holdout):
        corners = cal.find_corners(image, PATTERN)
        und = cal.undistort_points(corners, result)
        _, rvec, tvec = cv2.solvePnP(obj, corners, result.camera_matrix, result.dist_coeffs)
        proj, _ = cv2.projectPoints(obj, rvec, tvec, result.camera_matrix, result.dist_coeffs)
        pnp = np.sqrt(((proj.reshape(-1, 2) - corners) ** 2).sum(axis=1).mean())
        print(f"  {i:4d}  {homography_residual(corners):8.3f} -> {homography_residual(und):6.3f}"
              f"{'':30s}{pnp:6.3f}")  # fmt: skip

    print("\n4. Effect of the number of views (first n training views, k3 fixed):")
    print(f"  {'views':18s} {'rms':>6s} {'fx%':>7s} {'fy%':>7s} {'cx':>6s} {'cy':>6s}")
    for n in (3, 5, 8, 12, 15):
        print("  " + intrinsics_row(f"n={n}", cal.calibrate(images[:n], PATTERN, SQUARE)))

    print("\n5. Millimetre measurement of known objects (errors in mm):")
    rvec = np.deg2rad([18.0, -22.0, 4.0])
    tvec = np.array([-85.0, -30.0, 520.0])
    scene = degrade(syn.render_plane(scene_plane, rays, rvec, tvec, SS), rng)
    print(f"  {'method':34s} {'d30':>6s} {'d16':>6s} {'len50':>6s} {'wid20':>6s} {'dist':>6s}")

    # a) naive: raw image, one scale from the board's mean corner spacing.
    raw_corners = cal.find_corners(scene, PATTERN)
    s_raw = cal.pixels_per_unit(raw_corners, PATTERN, SQUARE)
    grid = raw_corners.reshape(PATTERN[1], PATTERN[0], 2)
    x_min = (grid[:, -1, 0] + 1.25 * (grid[:, -1, 0] - grid[:, -2, 0])).max()  # past the board
    report_objects(
        "raw image, single scale", measure_objects(scene, x_min, s_raw),
        lambda p: (p[0] / s_raw, p[1] / s_raw),
    )  # fmt: skip

    # b) perspective rectification on the distorted image (no lens correction).
    # c) undistort first, then rectify (the intended pipeline).
    x0, y0, x1, y1 = SHEET
    out_size = (round((y1 - y0) * PX_PER_MM), round((x1 - x0) * PX_PER_MM))
    dst = (obj[:, :2] - [x0, y0]) * PX_PER_MM

    def plane_mm(p):
        return (p[0] / PX_PER_MM + x0, p[1] / PX_PER_MM + y0)

    rect_x_min = (190 - x0) * PX_PER_MM
    rect_raw, _ = cal.perspective_warp(scene, raw_corners, dst, out_size)
    report_objects(
        "rectified, no undistortion", measure_objects(rect_raw, rect_x_min, PX_PER_MM), plane_mm
    )
    undistorted = cal.undistort(scene, result)
    und_corners = cal.find_corners(undistorted, PATTERN)
    rectified, _ = cal.perspective_warp(undistorted, und_corners, dst, out_size)
    report_objects(
        "undistorted + rectified", measure_objects(rectified, rect_x_min, PX_PER_MM), plane_mm
    )

    objects, meas, _ = measure_objects(rectified, rect_x_min, PX_PER_MM)
    labels = [f"{2 * math.sqrt(m.area / math.pi) / PX_PER_MM:.1f}mm" for m in meas]
    annotated = ms.annotate_measurements(rectified, meas, labels)
    panel = side_by_side(
        [scene, undistorted, annotated],
        ["synthetic view", "undistorted", f"rectified {PX_PER_MM:.0f} px/mm"],
        height=320,
    )
    with tempfile.TemporaryDirectory() as tmp:
        out = args.out or Path(tmp)
        out.mkdir(parents=True, exist_ok=True)
        cv2.imwrite(str(out / "calibration.png"), panel)
        cal.save_calibration(out / "calibration.json", result)
        note = "" if args.out else " (temp, deleted on exit)"
        print(f"\nSaved {out / 'calibration.png'} and calibration.json{note}")
        if args.show:
            show(panel, "calibration")


if __name__ == "__main__":
    main()
