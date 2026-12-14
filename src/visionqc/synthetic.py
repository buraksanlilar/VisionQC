"""Synthetic shapes with analytically known geometry, for tests and demos.

Coordinates follow OpenCV's pixel-index convention: pixel ``(i, j)`` is centred at ``(x=j, y=i)``
and covers ``[j - 0.5, j + 0.5) x [i - 0.5, i + 0.5)``. Shapes are continuous (sub-pixel
centres, any rotation); a pixel becomes foreground when at least half of it is covered,
estimated by drawing at ``supersample`` times the resolution and averaging.

``camera_rays`` + ``render_plane`` render a textured plane (e.g. ``chessboard_plane``) through
a pinhole camera with OpenCV lens distortion, so calibration has exact ground truth
(``cv2.projectPoints`` of the same camera gives the true image positions).
"""

from collections.abc import Callable, Sequence

import cv2
import numpy as np

_SHIFT = 4  # fixed-point bits for sub-pixel drawing in OpenCV


def _check_size(size: tuple[int, int], supersample: int) -> None:
    if len(size) != 2 or any(isinstance(v, bool) or not isinstance(v, int) or v < 1 for v in size):
        raise ValueError(f"size must be (height, width) positive integers, got {size!r}")
    if isinstance(supersample, bool) or not isinstance(supersample, int) or supersample < 1:
        raise ValueError(f"supersample must be an integer >= 1, got {supersample!r}")


def _to_hires(points: np.ndarray, s: int) -> np.ndarray:
    """Map low-res coordinates to fixed-point high-res coordinates."""
    return np.rint(((points + 0.5) * s - 0.5) * (1 << _SHIFT)).astype(np.int32)


def _coverage(hires: np.ndarray, size: tuple[int, int]) -> np.ndarray:
    h, w = size
    s = hires.shape[0] // h
    return (hires.reshape(h, s, w, s).mean(axis=(1, 3)) / 255.0).astype(np.float32)


def _binarize(coverage: np.ndarray) -> np.ndarray:
    return np.where(coverage >= 0.5, 255, 0).astype(np.uint8)


def polygon_coverage(
    size: tuple[int, int], points: Sequence[Sequence[float]], supersample: int = 8
) -> np.ndarray:
    """Fraction (float32, 0..1) of each pixel covered by the polygon ``points`` [(x, y), ...]."""
    _check_size(size, supersample)
    pts = np.asarray(points, dtype=np.float64)
    if pts.ndim != 2 or pts.shape[1] != 2 or len(pts) < 3:
        raise ValueError("points must be at least 3 (x, y) pairs")
    hires = np.zeros((size[0] * supersample, size[1] * supersample), np.uint8)
    cv2.fillPoly(hires, [_to_hires(pts, supersample)], 255, cv2.LINE_8, _SHIFT)
    return _coverage(hires, size)


def polygon_mask(
    size: tuple[int, int], points: Sequence[Sequence[float]], supersample: int = 8
) -> np.ndarray:
    """Mask (0/255) of a filled polygon given by ``points`` [(x, y), ...]."""
    return _binarize(polygon_coverage(size, points, supersample))


def disc_coverage(
    size: tuple[int, int], center: tuple[float, float], radius: float, supersample: int = 8
) -> np.ndarray:
    """Fraction (float32, 0..1) of each pixel covered by a disc; ``radius`` in pixels."""
    _check_size(size, supersample)
    if radius <= 0:
        raise ValueError(f"radius must be > 0, got {radius!r}")
    hires = np.zeros((size[0] * supersample, size[1] * supersample), np.uint8)
    c = _to_hires(np.asarray(center, dtype=np.float64), supersample)
    r = int(round(radius * supersample * (1 << _SHIFT)))
    cv2.circle(hires, (int(c[0]), int(c[1])), r, 255, -1, cv2.LINE_8, _SHIFT)
    return _coverage(hires, size)


def disc_mask(
    size: tuple[int, int], center: tuple[float, float], radius: float, supersample: int = 8
) -> np.ndarray:
    """Mask of a filled disc; ``radius`` in pixels."""
    return _binarize(disc_coverage(size, center, radius, supersample))


def rectangle_points(
    center: tuple[float, float], length: float, width: float, angle: float = 0.0
) -> np.ndarray:
    """Corners of a rectangle whose ``length`` side is at ``angle`` degrees.

    Angles are counter-clockwise as seen on screen (y axis points down in the image).
    """
    a = np.deg2rad(angle)
    u = np.array([np.cos(a), -np.sin(a)]) * length / 2  # along the length, screen CCW
    v = np.array([np.sin(a), np.cos(a)]) * width / 2
    c = np.asarray(center, dtype=np.float64)
    return np.array([c - u - v, c + u - v, c + u + v, c - u + v])


def chessboard_plane(
    pattern: tuple[int, int], square: float, margin: float | None = None
) -> Callable[[np.ndarray, np.ndarray], np.ndarray]:
    """Intensity function ``f(X, Y)`` of a chessboard on a plane (units of ``square``, e.g. mm).

    ``pattern`` is the number of inner corners ``(columns, rows)`` as used by OpenCV; inner
    corner ``(c, r)`` lies at ``(X, Y) = (c * square, r * square)``, matching
    ``calibration.board_points``. The board has ``columns + 1`` x ``rows + 1`` squares, the
    top-left one black, inside a white ``margin`` (default one square). Outside the margin the
    plane is mid-gray.
    """
    cols, rows = pattern
    if cols < 2 or rows < 2 or square <= 0:
        raise ValueError("pattern needs >= 2 inner corners per side and square must be > 0")
    margin = square if margin is None else margin

    def f(x: np.ndarray, y: np.ndarray) -> np.ndarray:
        i, j = np.floor(x / square), np.floor(y / square)
        on_board = (i >= -1) & (i < cols) & (j >= -1) & (j < rows)
        inside = (x >= -square - margin) & (x < cols * square + margin)
        inside &= (y >= -square - margin) & (y < rows * square + margin)
        out = np.where(inside, 255.0, 128.0)
        return np.where(on_board & ((i + j) % 2 == 0), 0.0, out)

    return f


def camera_rays(
    camera_matrix: np.ndarray,
    dist_coeffs: np.ndarray,
    size: tuple[int, int],
    supersample: int = 4,
) -> np.ndarray:
    """Normalized ray directions ``(x, y, 1)`` of a distorted pinhole camera, shape
    ``(H*s, W*s, 3)`` for ``s = supersample`` sub-pixel samples per pixel side.

    Each sample point is undistorted with ``cv2.undistortPoints`` iterated to convergence
    (OpenCV's model, the inverse of ``cv2.projectPoints``). Compute once per camera and reuse
    for every view: this is the slow part of rendering.
    """
    _check_size(size, supersample)
    h, w = size
    s = supersample
    ys, xs = np.mgrid[0 : h * s, 0 : w * s].astype(np.float64)
    pts = np.stack([(xs + 0.5) / s - 0.5, (ys + 0.5) / s - 0.5], axis=-1).reshape(-1, 1, 2)
    criteria = (cv2.TERM_CRITERIA_COUNT | cv2.TERM_CRITERIA_EPS, 50, 1e-9)
    k = np.asarray(camera_matrix, np.float64)
    d = np.asarray(dist_coeffs, np.float64)
    norm = cv2.undistortPoints(pts, k, d, criteria=criteria).reshape(h * s, w * s, 2)
    return np.concatenate([norm, np.ones((h * s, w * s, 1))], axis=2)


def render_plane(
    intensity: Callable[[np.ndarray, np.ndarray], np.ndarray],
    rays: np.ndarray,
    rvec: np.ndarray,
    tvec: np.ndarray,
    supersample: int = 4,
) -> np.ndarray:
    """Gray image (uint8) of the plane ``Z = 0`` seen along ``rays`` (from ``camera_rays``).

    ``intensity(X, Y)`` gives plane intensities (0..255) at plane coordinates; ``rvec``/``tvec``
    map plane to camera coordinates as in ``cv2.projectPoints``. Each output pixel averages its
    ``supersample**2`` rays (must match ``camera_rays``). Rays that miss the plane in front of
    the camera get intensity 0.
    """
    hs, ws, _ = rays.shape
    s = supersample
    if hs % s or ws % s:
        raise ValueError("rays shape does not match supersample")
    r = cv2.Rodrigues(np.asarray(rvec, np.float64))[0]
    t = np.asarray(tvec, np.float64).reshape(3)
    d = rays.reshape(-1, 3) @ r  # rows: R^T ray, the ray direction in plane coordinates
    o = -(r.T @ t)  # camera centre in plane coordinates
    with np.errstate(divide="ignore", invalid="ignore"):
        lam = -o[2] / d[:, 2]  # intersection with Z = 0
    hit = np.isfinite(lam) & (lam > 0)
    lam = np.where(hit, lam, 0.0)
    plane = o + lam[:, None] * d
    values = np.where(hit, intensity(plane[:, 0], plane[:, 1]), 0.0)
    image = values.reshape(hs // s, s, ws // s, s).mean(axis=(1, 3))
    return np.clip(np.rint(image), 0, 255).astype(np.uint8)


def ellipse_points(
    center: tuple[float, float], a: float, b: float, angle: float = 0.0, n: int = 720
) -> np.ndarray:
    """Polygon approximating an ellipse with semi-axes ``a`` (major, at ``angle``) and ``b``."""
    t = np.linspace(0, 2 * np.pi, n, endpoint=False)
    rad = np.deg2rad(angle)
    x, y = a * np.cos(t), b * np.sin(t)
    xs = center[0] + x * np.cos(rad) + y * np.sin(rad)
    ys = center[1] - x * np.sin(rad) + y * np.cos(rad)
    return np.stack([xs, ys], axis=1)


# Component geometry in units of ``scale`` (pixels at scale 1), relative to the body centre,
# x along the body length. Intensities: dark body, bright pins, mid-gray pin-1 marker.
_BODY = (40.0, 24.0)
_PIN = (4.0, 7.0)  # along length, sticking out of the long sides
_PIN_X = (-13.5, -4.5, 4.5, 13.5)
_MARKER = ((-13.0, -6.0), 3.0)
COMPONENT_INTENSITY = {"body": 45, "pins": 215, "marker": 150}


def component_extent(scale: float = 1.0) -> float:
    """Radius (px) of a circle around the component centre that contains it at any angle."""
    half_w = _BODY[1] / 2 + _PIN[1]
    return float(np.hypot(_BODY[0] / 2, half_w) * scale)


def draw_component(
    image: np.ndarray,
    center: tuple[float, float],
    angle: float = 0.0,
    scale: float = 1.0,
    supersample: int = 8,
) -> np.ndarray:
    """Copy of gray ``image`` with a synthetic IC-like component painted at ``center``.

    Body 40x24 px (at ``scale`` 1) with four pins on each long side and a pin-1 marker, so the
    pattern is not symmetric under rotation. ``angle`` in degrees, counter-clockwise on screen.
    Shapes are anti-aliased (pixel coverage from supersampling), so sub-pixel positions are
    faithful; blur the result to imitate optics. Parts outside the image are clipped.
    """
    if image.ndim != 2 or image.dtype != np.uint8:
        raise ValueError("image must be a gray uint8 array")
    if scale <= 0:
        raise ValueError(f"scale must be > 0, got {scale!r}")
    out = image.copy()
    r = int(np.ceil(component_extent(scale))) + 2
    cx, cy = center
    x0, y0 = int(np.floor(cx)) - r, int(np.floor(cy)) - r
    size = (2 * r + 1, 2 * r + 1)
    local = (cx - x0, cy - y0)
    a = np.deg2rad(angle)
    u = np.array([np.cos(a), -np.sin(a)])  # body length direction on screen
    v = np.array([np.sin(a), np.cos(a)])

    def at(px: float, py: float) -> tuple[float, float]:
        p = np.array(local) + scale * (px * u + py * v)
        return float(p[0]), float(p[1])

    def rect(px: float, py: float, length: float, width: float) -> np.ndarray:
        return polygon_coverage(
            size, rectangle_points(at(px, py), length * scale, width * scale, angle), supersample
        )

    layers = []
    for py in (-(_BODY[1] + _PIN[1]) / 2, (_BODY[1] + _PIN[1]) / 2):
        for px in _PIN_X:
            layers.append((rect(px, py, *_PIN), COMPONENT_INTENSITY["pins"]))
    layers.append((rect(0.0, 0.0, *_BODY), COMPONENT_INTENSITY["body"]))
    (mx, my), mr = _MARKER
    marker = disc_coverage(size, at(mx, my), mr * scale, supersample)
    layers.append((marker, COMPONENT_INTENSITY["marker"]))

    # Paste the patch, clipped to the image.
    h, w = image.shape
    ys, xs = slice(max(y0, 0), min(y0 + size[0], h)), slice(max(x0, 0), min(x0 + size[1], w))
    if ys.start >= ys.stop or xs.start >= xs.stop:
        return out
    region = out[ys, xs].astype(np.float32)
    for coverage, value in layers:  # painter's order: pins, body over them, marker on top
        c = coverage[ys.start - y0 : ys.stop - y0, xs.start - x0 : xs.stop - x0]
        region = region * (1 - c) + value * c
    out[ys, xs] = np.clip(np.rint(region), 0, 255).astype(np.uint8)
    return out
