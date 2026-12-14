"""Camera calibration from chessboard images, undistortion, perspective correction and scale.

Camera model: OpenCV pinhole with radial/tangential distortion ``(k1, k2, p1, p2, k3)``.
Pixel coordinates follow OpenCV's pixel-index convention (pixel ``(i, j)`` centred at
``(x=j, y=i)``). Board units (``square``) are the caller's choice, typically millimetres.

Calibration results are stored as JSON (no pickle). Accuracy on synthetic views with known
ground truth is documented in ``docs/algorithms/calibration.md``.
"""

import json
import math
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path

import cv2
import numpy as np

from visionqc import preprocessing as pp

_MAX_JSON_BYTES = 1_000_000


@dataclass(frozen=True)
class Calibration:
    """Intrinsic calibration of one camera.

    ``rms`` is the RMS reprojection error in pixels over all corners of the views used;
    ``per_view_errors`` the RMS per view; ``used`` the indices of the input images in which
    the board was found.
    """

    camera_matrix: np.ndarray  # 3x3
    dist_coeffs: np.ndarray  # (k1, k2, p1, p2, k3)
    image_size: tuple[int, int]  # height, width
    rms: float
    per_view_errors: tuple[float, ...]
    used: tuple[int, ...]


def _check_pattern(pattern: tuple[int, int]) -> None:
    if (
        len(pattern) != 2
        or any(isinstance(v, bool) or not isinstance(v, int) or v < 2 for v in pattern)
        or pattern[0] == pattern[1]
    ):
        raise ValueError(
            f"pattern must be (columns, rows) inner corners, >= 2 each and unequal "
            f"(a square board has an ambiguous orientation), got {pattern!r}"
        )


def board_points(pattern: tuple[int, int], square: float) -> np.ndarray:
    """Inner-corner coordinates ``(N, 3)`` float32 on the board plane ``Z = 0``, row by row.

    Corner ``(c, r)`` is at ``(c * square, r * square, 0)``.
    """
    _check_pattern(pattern)
    if square <= 0:
        raise ValueError(f"square must be > 0, got {square!r}")
    cols, rows = pattern
    grid = np.mgrid[0:cols, 0:rows].T.reshape(-1, 2) * square
    return np.hstack([grid, np.zeros((len(grid), 1))]).astype(np.float32)


def find_corners(image: np.ndarray, pattern: tuple[int, int]) -> np.ndarray | None:
    """Sub-pixel inner chessboard corners ``(N, 2)`` float32 in row-by-row order, or ``None``.

    Uses ``cv2.findChessboardCornersSB`` with ``CALIB_CB_ACCURACY`` (sector-based detector);
    on synthetic views its mean corner error was lower than ``findChessboardCorners`` +
    ``cornerSubPix`` (see the algorithm doc). The whole board must be visible.

    The detector may number the corners from either end. When ``columns + rows`` is odd
    (e.g. 9x6) the board is not symmetric under a 180 degree turn, and the order is made
    unique: corner 0 is the one diagonally touching a black outer corner square, matching
    ``board_points`` for a board whose top-left square is black. With an even sum the
    detector's order is returned unchanged.
    """
    _check_pattern(pattern)
    gray = pp.to_gray(image)
    found, corners = cv2.findChessboardCornersSB(gray, pattern, flags=cv2.CALIB_CB_ACCURACY)
    if not found:
        return None
    corners = corners.reshape(-1, 2).astype(np.float32)
    if sum(pattern) % 2 == 1 and not _first_corner_at_black(gray, corners, pattern[0]):
        corners = corners[::-1].copy()
    return corners


def _first_corner_at_black(gray: np.ndarray, corners: np.ndarray, cols: int) -> bool:
    """True if the outer square diagonal to corner 0 is darker than its side neighbour."""
    c0 = corners[0].astype(np.float64)
    dx, dy = corners[1] - c0, corners[cols] - c0
    diagonal = c0 - 0.5 * (dx + dy)  # centre of the square outside corner 0
    side = c0 + 0.5 * (dx - dy)  # centre of the adjacent square along the first row

    def sample(p: np.ndarray) -> float:
        return float(cv2.getRectSubPix(gray, (3, 3), (float(p[0]), float(p[1]))).mean())

    return sample(diagonal) < sample(side)


def calibrate(
    images: Iterable[np.ndarray],
    pattern: tuple[int, int],
    square: float,
    min_views: int = 3,
    flags: int = cv2.CALIB_FIX_K3,
) -> Calibration:
    """Calibrate a camera from chessboard views of one size.

    Images where the board is not found are skipped (see ``Calibration.used``); fewer than
    ``min_views`` usable views raise ``ValueError``. ``flags`` are passed to
    ``cv2.calibrateCamera``. The default fixes ``k3 = 0``: with a handful of views a free
    ``k3`` trades off against ``k2`` and produced implausible coefficients at the same RMS
    (see the algorithm doc); pass ``flags=0`` for wide-angle lenses that need it.
    """
    if isinstance(min_views, bool) or not isinstance(min_views, int) or min_views < 1:
        raise ValueError(f"min_views must be an integer >= 1, got {min_views!r}")
    obj = board_points(pattern, square)
    obj_points, img_points, used = [], [], []
    size = None
    for i, image in enumerate(images):
        pp._check_image(image)
        if size is None:
            size = image.shape[:2]
        elif image.shape[:2] != size:
            raise ValueError(f"image {i} has size {image.shape[:2]}, expected {size}")
        corners = find_corners(image, pattern)
        if corners is not None:
            obj_points.append(obj)
            img_points.append(corners)
            used.append(i)
    if len(used) < min_views:
        raise ValueError(f"board found in {len(used)} image(s), need at least {min_views}")
    h, w = size
    rms, k, d, _, _, _, _, per_view = cv2.calibrateCameraExtended(
        obj_points, img_points, (w, h), None, None, flags=flags
    )
    return Calibration(
        camera_matrix=k,
        dist_coeffs=d.reshape(-1)[:5],
        image_size=(h, w),
        rms=float(rms),
        per_view_errors=tuple(float(e) for e in per_view.reshape(-1)),
        used=tuple(used),
    )


def undistort(image: np.ndarray, calibration: Calibration) -> np.ndarray:
    """Remove lens distortion, keeping the calibrated camera matrix (same scale and centre).

    Areas without a source pixel (image borders under barrel distortion) are black.
    """
    pp._check_image(image)
    if image.shape[:2] != calibration.image_size:
        raise ValueError(
            f"image size {image.shape[:2]} differs from calibration {calibration.image_size}"
        )
    return cv2.undistort(image, calibration.camera_matrix, calibration.dist_coeffs)


def undistort_points(points: np.ndarray, calibration: Calibration) -> np.ndarray:
    """Pixel positions ``(N, 2)`` with distortion removed (same camera matrix)."""
    pts = np.asarray(points, np.float64).reshape(-1, 1, 2)
    criteria = (cv2.TERM_CRITERIA_COUNT | cv2.TERM_CRITERIA_EPS, 50, 1e-9)
    k = calibration.camera_matrix
    out = cv2.undistortPoints(pts, k, calibration.dist_coeffs, P=k, criteria=criteria)
    return out.reshape(-1, 2)


def perspective_warp(
    image: np.ndarray,
    src_points: np.ndarray,
    dst_points: np.ndarray,
    size: tuple[int, int],
) -> tuple[np.ndarray, np.ndarray]:
    """Warp ``image`` so ``src_points`` land on ``dst_points``; output ``size`` is (h, w).

    Four point pairs give an exact homography; more are fitted by least squares (use
    undistorted points: a homography cannot model lens distortion). Returns the warped image
    and the 3x3 homography.
    """
    pp._check_image(image)
    src = np.asarray(src_points, np.float64).reshape(-1, 2)
    dst = np.asarray(dst_points, np.float64).reshape(-1, 2)
    if len(src) < 4 or src.shape != dst.shape:
        raise ValueError("need at least 4 matching (x, y) point pairs")
    h, w = size
    if h < 1 or w < 1:
        raise ValueError(f"size must be positive (height, width), got {size!r}")
    homography, _ = cv2.findHomography(src, dst, 0)
    if homography is None:
        raise ValueError("homography could not be estimated (degenerate points?)")
    return cv2.warpPerspective(image, homography, (w, h), flags=cv2.INTER_LINEAR), homography


def pixels_per_unit(corners: np.ndarray, pattern: tuple[int, int], square: float) -> float:
    """Image scale from detected corners: mean adjacent-corner distance / ``square``.

    Valid only for a plane seen head-on (or rectified with ``perspective_warp``) without
    distortion; under perspective the scale varies across the image.
    """
    _check_pattern(pattern)
    if square <= 0:
        raise ValueError(f"square must be > 0, got {square!r}")
    cols, rows = pattern
    c = np.asarray(corners, np.float64).reshape(rows, cols, 2)
    steps = np.concatenate(
        [
            np.linalg.norm(np.diff(c, axis=1), axis=2).ravel(),
            np.linalg.norm(np.diff(c, axis=0), axis=2).ravel(),
        ]
    )
    return float(steps.mean() / square)


def save_calibration(path: str | Path, calibration: Calibration) -> None:
    """Write a calibration as JSON."""
    data = {
        "image_size": list(calibration.image_size),
        "camera_matrix": calibration.camera_matrix.tolist(),
        "dist_coeffs": calibration.dist_coeffs.tolist(),
        "rms": calibration.rms,
        "per_view_errors": list(calibration.per_view_errors),
        "used": list(calibration.used),
    }
    Path(path).write_text(json.dumps(data, indent=2), encoding="utf-8")


def load_calibration(path: str | Path) -> Calibration:
    """Read and validate a calibration written by ``save_calibration``."""
    p = Path(path)
    if p.stat().st_size > _MAX_JSON_BYTES:
        raise ValueError(f"{p} is larger than {_MAX_JSON_BYTES} bytes")
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
        k = np.array(data["camera_matrix"], dtype=np.float64)
        d = np.array(data["dist_coeffs"], dtype=np.float64)
        size = tuple(int(v) for v in data["image_size"])
        rms = float(data["rms"])
        per_view = tuple(float(v) for v in data["per_view_errors"])
        used = tuple(int(v) for v in data["used"])
    except (json.JSONDecodeError, KeyError, TypeError, ValueError) as exc:
        raise ValueError(f"{p} is not a valid calibration file: {exc}") from exc
    if k.shape != (3, 3) or d.shape != (5,) or len(size) != 2 or min(size) < 1:
        raise ValueError(f"{p}: camera_matrix must be 3x3, dist_coeffs 5 values, size (h, w)")
    if not (np.isfinite(k).all() and np.isfinite(d).all() and math.isfinite(rms)):
        raise ValueError(f"{p}: non-finite values")
    return Calibration(k, d, (size[0], size[1]), rms, per_view, used)
