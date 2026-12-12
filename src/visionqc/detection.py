"""Edge detection, object detection from masks, counting and annotation.

Objects are found as outer contours of a binary mask (uint8 0/255, see ``segmentation``).
Each object carries its contour, area, axis-aligned and rotated boxes, centroid and number of
holes. Touching objects form one region and are counted as one; separating them needs a
later method (e.g. watershed), not this module.

``OPERATIONS`` extends ``segmentation.OPERATIONS`` with ``sobel``, ``canny`` and
``remove_small`` so a JSON pipeline can produce edge maps or cleaned masks.
"""

from collections.abc import Callable, Sequence
from dataclasses import dataclass

import cv2
import numpy as np

from visionqc import preprocessing as pp
from visionqc import segmentation as seg
from visionqc.preprocessing import _check_image
from visionqc.segmentation import _check_mask


@dataclass(frozen=True)
class DetectedObject:
    """One object found in a mask. Coordinates are pixels, origin top-left, x right, y down.

    ``area`` is the contour polygon area through boundary pixel centres, holes included: a
    filled 20x30 rectangle gives 19*29 = 551, not 600. Exact measurement is Phase 05.
    ``rotated_box`` is ``cv2.minAreaRect`` output ``((cx, cy), (w, h), angle)`` in OpenCV's
    angle convention.
    """

    contour: np.ndarray
    area: float
    bbox: tuple[int, int, int, int]  # x, y, w, h
    rotated_box: tuple[tuple[float, float], tuple[float, float], float]
    centroid: tuple[float, float]  # x, y (contour moments)
    holes: int


def _check_non_negative(name: str, value: float) -> None:
    if isinstance(value, bool) or not isinstance(value, int | float) or value < 0:
        raise ValueError(f"{name} must be a number >= 0, got {value!r}")


def sobel(image: np.ndarray, ksize: int = 3) -> np.ndarray:
    """Gradient magnitude ``sqrt(gx^2 + gy^2)`` of the gray image, saturated to uint8."""
    gray = pp.to_gray(image)
    if ksize not in (1, 3, 5, 7):
        raise ValueError(f"ksize must be 1, 3, 5 or 7, got {ksize!r}")
    gx = cv2.Sobel(gray, cv2.CV_32F, 1, 0, ksize=ksize)
    gy = cv2.Sobel(gray, cv2.CV_32F, 0, 1, ksize=ksize)
    return np.clip(np.rint(cv2.magnitude(gx, gy)), 0, 255).astype(np.uint8)


def canny(
    image: np.ndarray,
    low: float = 50,
    high: float = 150,
    aperture: int = 3,
    l2_gradient: bool = False,
) -> np.ndarray:
    """Canny edge map (0/255): thin edges, hysteresis between ``low`` and ``high``."""
    gray = pp.to_gray(image)
    _check_non_negative("low", low)
    _check_non_negative("high", high)
    if low > high:
        raise ValueError(f"low must not exceed high, got {low} > {high}")
    if aperture not in (3, 5, 7):
        raise ValueError(f"aperture must be 3, 5 or 7, got {aperture!r}")
    return cv2.Canny(gray, low, high, apertureSize=aperture, L2gradient=l2_gradient)


def _check_connectivity(connectivity: int) -> None:
    if connectivity not in (4, 8):
        raise ValueError(f"connectivity must be 4 or 8, got {connectivity!r}")


def count_components(mask: np.ndarray, connectivity: int = 8, min_area: int = 1) -> int:
    """Number of connected foreground regions with at least ``min_area`` pixels.

    With ``connectivity=8`` diagonal neighbours join; with 4 only edge neighbours do.
    """
    _check_mask(mask)
    _check_connectivity(connectivity)
    _check_non_negative("min_area", min_area)
    _, _, stats, _ = cv2.connectedComponentsWithStats(mask, connectivity=connectivity)
    return int(np.count_nonzero(stats[1:, cv2.CC_STAT_AREA] >= min_area))


def remove_small(mask: np.ndarray, min_area: int = 20, connectivity: int = 8) -> np.ndarray:
    """Drop connected regions with fewer than ``min_area`` pixels; keep the rest unchanged."""
    _check_mask(mask)
    _check_connectivity(connectivity)
    _check_non_negative("min_area", min_area)
    _, labels, stats, _ = cv2.connectedComponentsWithStats(mask, connectivity=connectivity)
    keep = stats[:, cv2.CC_STAT_AREA] >= min_area
    keep[0] = False  # label 0 is background
    return np.where(keep[labels] & (mask > 0), 255, 0).astype(np.uint8)


def find_objects(
    mask: np.ndarray, min_area: float = 0, max_area: float | None = None
) -> list[DetectedObject]:
    """Find objects as outer contours of ``mask``, filtered by contour ``area``.

    Objects are sorted top-to-bottom, then left-to-right by bounding box. An object lying
    inside another object's hole is returned as a separate object.
    """
    _check_mask(mask)
    _check_non_negative("min_area", min_area)
    if max_area is not None:
        _check_non_negative("max_area", max_area)
        if max_area < min_area:
            raise ValueError(f"max_area must be >= min_area, got {max_area} < {min_area}")
    # RETR_CCOMP: two levels; outer boundaries have no parent, their holes point to them.
    contours, hierarchy = cv2.findContours(mask, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_SIMPLE)
    if hierarchy is None:
        return []
    parents = hierarchy[0][:, 3]
    holes = np.bincount(parents[parents >= 0], minlength=len(contours))
    objects = []
    for i, contour in enumerate(contours):
        if parents[i] >= 0:
            continue
        area = cv2.contourArea(contour)
        if area < min_area or (max_area is not None and area > max_area):
            continue
        m = cv2.moments(contour)
        if m["m00"] > 0:
            centroid = (m["m10"] / m["m00"], m["m01"] / m["m00"])
        else:  # line or point: polygon has no area, fall back to the point mean
            cx, cy = contour.reshape(-1, 2).mean(axis=0)
            centroid = (float(cx), float(cy))
        (rcx, rcy), (rw, rh), angle = cv2.minAreaRect(contour)
        objects.append(
            DetectedObject(
                contour=contour,
                area=float(area),
                bbox=tuple(int(v) for v in cv2.boundingRect(contour)),
                rotated_box=((float(rcx), float(rcy)), (float(rw), float(rh)), float(angle)),
                centroid=centroid,
                holes=int(holes[i]),
            )
        )
    objects.sort(key=lambda o: (o.bbox[1], o.bbox[0]))
    return objects


def annotate(
    image: np.ndarray,
    objects: Sequence[DetectedObject],
    show_rotated: bool = True,
    show_count: bool = True,
) -> np.ndarray:
    """Return a BGR copy of ``image`` with contours (green), boxes (blue / rotated: yellow),
    centroids (red) and object indices drawn. The input is not modified."""
    _check_image(image)
    out = cv2.cvtColor(image, cv2.COLOR_GRAY2BGR) if image.ndim == 2 else image.copy()
    for i, obj in enumerate(objects):
        cv2.drawContours(out, [obj.contour], -1, (0, 200, 0), 1)
        x, y, w, h = obj.bbox
        cv2.rectangle(out, (x, y), (x + w - 1, y + h - 1), (255, 120, 0), 1)
        if show_rotated:
            box = cv2.boxPoints(obj.rotated_box).round().astype(np.int32)
            cv2.polylines(out, [box], True, (0, 220, 220), 1)
        cx, cy = round(obj.centroid[0]), round(obj.centroid[1])
        cv2.drawMarker(out, (cx, cy), (0, 0, 255), cv2.MARKER_CROSS, 7, 1)
        cv2.putText(out, str(i), (x, max(y - 3, 10)), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (0, 0, 255), 1)
    if show_count:
        label = f"count: {len(objects)}"
        cv2.rectangle(out, (0, out.shape[0] - 20), (110, out.shape[0]), (0, 0, 0), -1)
        cv2.putText(
            out, label, (4, out.shape[0] - 6), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (255, 255, 255), 1
        )
    return out


OPERATIONS: dict[str, Callable[..., np.ndarray]] = {
    **seg.OPERATIONS,
    "sobel": sobel,
    "canny": canny,
    "remove_small": remove_small,
}
