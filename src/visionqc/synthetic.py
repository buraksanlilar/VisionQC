"""Synthetic shapes with analytically known geometry, for tests and demos.

Coordinates follow OpenCV's pixel-index convention: pixel ``(i, j)`` is centred at ``(x=j, y=i)``
and covers ``[j - 0.5, j + 0.5) x [i - 0.5, i + 0.5)``. Shapes are continuous (sub-pixel
centres, any rotation); a pixel becomes foreground when at least half of it is covered,
estimated by drawing at ``supersample`` times the resolution and averaging.
"""

from collections.abc import Sequence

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


def _downsample(hires: np.ndarray, size: tuple[int, int]) -> np.ndarray:
    h, w = size
    s = hires.shape[0] // h
    coverage = hires.reshape(h, s, w, s).mean(axis=(1, 3))
    return np.where(coverage >= 127.5, 255, 0).astype(np.uint8)


def polygon_mask(
    size: tuple[int, int], points: Sequence[Sequence[float]], supersample: int = 8
) -> np.ndarray:
    """Mask (0/255) of a filled polygon given by ``points`` [(x, y), ...]."""
    _check_size(size, supersample)
    pts = np.asarray(points, dtype=np.float64)
    if pts.ndim != 2 or pts.shape[1] != 2 or len(pts) < 3:
        raise ValueError("points must be at least 3 (x, y) pairs")
    hires = np.zeros((size[0] * supersample, size[1] * supersample), np.uint8)
    cv2.fillPoly(hires, [_to_hires(pts, supersample)], 255, cv2.LINE_8, _SHIFT)
    return _downsample(hires, size)


def disc_mask(
    size: tuple[int, int], center: tuple[float, float], radius: float, supersample: int = 8
) -> np.ndarray:
    """Mask of a filled disc; ``radius`` in pixels."""
    _check_size(size, supersample)
    if radius <= 0:
        raise ValueError(f"radius must be > 0, got {radius!r}")
    hires = np.zeros((size[0] * supersample, size[1] * supersample), np.uint8)
    c = _to_hires(np.asarray(center, dtype=np.float64), supersample)
    r = int(round(radius * supersample * (1 << _SHIFT)))
    cv2.circle(hires, (int(c[0]), int(c[1])), r, 255, -1, cv2.LINE_8, _SHIFT)
    return _downsample(hires, size)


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
