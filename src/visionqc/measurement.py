"""Geometric measurement of detected objects, shape classification and annotation.

All values are in pixels (calibration to millimetres is Phase 06). Coordinates follow OpenCV's
pixel-index convention: pixel ``(i, j)`` is centred at ``(x=j, y=i)``, y points down.
Angles are degrees in ``[0, 180)``, counter-clockwise as seen on screen, from the +x axis.

Accuracy on synthetic shapes is documented in ``docs/algorithms/measurement.md``.
"""

import math
from collections.abc import Sequence
from dataclasses import dataclass

import cv2
import numpy as np

from visionqc.detection import DetectedObject
from visionqc.preprocessing import _check_image
from visionqc.segmentation import _check_mask


@dataclass(frozen=True)
class Measurement:
    """Geometry of one object.

    - ``area``: foreground pixel count of the object, holes excluded.
    - ``perimeter``: outer boundary length; contour simplified with ``approxPolyDP`` (1 px) to
      remove the staircase of the pixel grid, which otherwise inflates it by up to ~7 %.
    - ``length`` / ``width``: long / short side of the minimum-area rotated rectangle around the
      boundary pixel centres (up to 1 px smaller than the pixel extent on axis-aligned edges).
    - ``circularity``: ``4*pi*area / perimeter**2``; 1 for a disc, lower for elongated or
      jagged shapes. Can exceed 1 slightly for very small objects.
    - ``convex_area`` / ``solidity``: area of the convex hull of the outer boundary, and
      outer-contour area / hull area (both polygons through boundary pixel centres, so they are
      comparable). 1 for convex shapes, lower with notches; holes do not affect it.
    - ``angle``: orientation of the principal (long) axis from second-order pixel moments;
      meaningless when ``aspect_ratio`` is close to 1 (discs, squares).
    - ``center``: centre of mass of the object's pixels.
    """

    area: int
    perimeter: float
    length: float
    width: float
    aspect_ratio: float
    circularity: float
    convex_area: float
    solidity: float
    angle: float
    center: tuple[float, float]
    hull: np.ndarray
    vertices: int  # corners of the simplified polygon (approxPolyDP, 2 % of perimeter)


def _orientation(m: dict[str, float]) -> float:
    """Principal axis angle (deg, [0, 180), CCW on screen) from central moments."""
    theta = 0.5 * math.atan2(2 * m["mu11"], m["mu20"] - m["mu02"])  # image coords, y down
    return (-math.degrees(theta)) % 180.0


def measure(
    mask: np.ndarray,
    objects: Sequence[DetectedObject],
    perimeter_epsilon: float = 1.0,
    vertex_epsilon: float = 0.02,
) -> list[Measurement]:
    """Measure each object of ``objects`` (from ``find_objects(mask)``), same order.

    ``perimeter_epsilon`` is the ``approxPolyDP`` tolerance in pixels used for the perimeter;
    ``vertex_epsilon`` the tolerance as a fraction of the perimeter used to count vertices.
    """
    _check_mask(mask)
    if perimeter_epsilon < 0 or not 0 < vertex_epsilon < 1:
        raise ValueError("perimeter_epsilon must be >= 0 and vertex_epsilon in (0, 1)")
    # Contours trace 8-connected regions, so each contour point lies inside exactly one
    # 8-connected component: its label selects the object's pixels (holes and islands excluded).
    _, labels = cv2.connectedComponents(mask, connectivity=8)
    results = []
    for obj in objects:
        x0, y0 = obj.contour[0, 0]
        label = labels[y0, x0]
        if label == 0:
            raise ValueError("Object contour does not lie on the mask; use find_objects(mask)")
        x, y, w, h = obj.bbox
        region = (labels[y : y + h, x : x + w] == label).astype(np.uint8)
        m = cv2.moments(region, binaryImage=True)
        area = int(m["m00"])
        center = (x + m["m10"] / area, y + m["m01"] / area)
        perimeter = cv2.arcLength(cv2.approxPolyDP(obj.contour, perimeter_epsilon, True), True)
        _, (a, b), _ = cv2.minAreaRect(obj.contour)
        length, width = max(a, b), min(a, b)
        hull = cv2.convexHull(obj.contour)
        hull_area = cv2.contourArea(hull)
        vertices = len(cv2.approxPolyDP(obj.contour, vertex_epsilon * perimeter, True))
        results.append(
            Measurement(
                area=area,
                perimeter=float(perimeter),
                length=float(length),
                width=float(width),
                aspect_ratio=float(length / width) if width > 0 else math.inf,
                circularity=float(4 * math.pi * area / perimeter**2) if perimeter > 0 else 0.0,
                convex_area=float(hull_area),
                solidity=float(obj.area / hull_area) if hull_area > 0 else 1.0,
                angle=_orientation(m),
                center=center,
                hull=hull,
                vertices=vertices,
            )
        )
    return results


def classify_shape(
    m: Measurement,
    circle_min_circularity: float = 0.85,
    square_max_aspect: float = 1.15,
    convex_min_solidity: float = 0.95,
) -> str:
    """Rule-based label: ``triangle``, ``square``, ``rectangle``, ``circle``, ``ellipse``
    or ``other``. Rules use the outer boundary only (a washer is a ``circle``)."""
    if m.solidity < convex_min_solidity:
        return "other"
    if m.vertices == 3:
        return "triangle"
    if m.vertices == 4:
        return "square" if m.aspect_ratio <= square_max_aspect else "rectangle"
    if m.circularity >= circle_min_circularity and m.aspect_ratio <= square_max_aspect:
        return "circle"
    if m.vertices > 4 and m.aspect_ratio > square_max_aspect:
        return "ellipse"
    return "other"


def distance(a: Measurement, b: Measurement) -> float:
    """Euclidean distance between the centres of two objects, in pixels."""
    return math.dist(a.center, b.center)


def distance_matrix(measurements: Sequence[Measurement]) -> np.ndarray:
    """Pairwise centre distances, shape ``(n, n)``."""
    c = np.array([m.center for m in measurements], dtype=np.float64).reshape(-1, 2)
    return np.hypot(*(c[:, None, :] - c[None, :, :]).transpose(2, 0, 1))


def annotate_measurements(
    image: np.ndarray, measurements: Sequence[Measurement], labels: Sequence[str] | None = None
) -> np.ndarray:
    """BGR copy of ``image`` with convex hulls, principal axes and text per object."""
    _check_image(image)
    if labels is not None and len(labels) != len(measurements):
        raise ValueError("labels and measurements must have the same length")
    out = cv2.cvtColor(image, cv2.COLOR_GRAY2BGR) if image.ndim == 2 else image.copy()
    for i, m in enumerate(measurements):
        cv2.polylines(out, [m.hull], True, (0, 220, 220), 1)
        cx, cy = m.center
        rad = math.radians(m.angle)
        dx, dy = math.cos(rad) * m.length / 2, -math.sin(rad) * m.length / 2
        fx = 16  # 4-bit fixed point: sub-pixel endpoints, no rounding step on near-flat axes
        p1 = (round((cx - dx) * fx), round((cy - dy) * fx))
        p2 = (round((cx + dx) * fx), round((cy + dy) * fx))
        cv2.line(out, p1, p2, (255, 120, 0), 1, cv2.LINE_8, 4)
        cv2.drawMarker(out, (round(cx), round(cy)), (0, 0, 255), cv2.MARKER_CROSS, 7, 1)
        lines = [labels[i]] if labels else []
        lines += [
            f"A={m.area} P={m.perimeter:.0f}",
            f"{m.length:.0f}x{m.width:.0f} {m.angle:.0f}deg",
        ]
        x, y = int(m.hull[:, 0, 0].min()), int(m.hull[:, 0, 1].max()) + 11
        for j, text in enumerate(lines):
            cv2.putText(
                out, text, (x, y + 11 * j), cv2.FONT_HERSHEY_SIMPLEX, 0.33, (255, 255, 255), 1
            )
    return out
