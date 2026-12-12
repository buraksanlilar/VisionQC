"""Thresholding, color segmentation, masking and morphology.

A mask is a single-channel uint8 array with values 0 (background) and 255 (foreground).
Threshold functions accept gray or BGR images (BGR is converted to gray first) and return a
mask. Morphology functions take a mask (or any gray image) and return one of the same shape.

``OPERATIONS`` extends ``preprocessing.OPERATIONS`` so one JSON pipeline can go from raw
image to cleaned mask: ``apply_pipeline(image, steps, segmentation.OPERATIONS)``.
"""

from collections.abc import Callable, Sequence

import cv2
import numpy as np

from visionqc import preprocessing as pp
from visionqc.preprocessing import _check_image, _check_odd_ksize

_ADAPTIVE_METHODS = {
    "mean": cv2.ADAPTIVE_THRESH_MEAN_C,
    "gaussian": cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
}
_KERNEL_SHAPES = {
    "rect": cv2.MORPH_RECT,
    "ellipse": cv2.MORPH_ELLIPSE,
    "cross": cv2.MORPH_CROSS,
}
_MORPH_OPS = {
    "erode": cv2.MORPH_ERODE,
    "dilate": cv2.MORPH_DILATE,
    "open": cv2.MORPH_OPEN,
    "close": cv2.MORPH_CLOSE,
}


def _check_mask(mask: np.ndarray, name: str = "mask") -> None:
    _check_image(mask)
    if mask.ndim != 2:
        raise ValueError(f"{name} must be single-channel (H, W), got shape {mask.shape}")


def _binary_type(inverse: bool) -> int:
    return cv2.THRESH_BINARY_INV if inverse else cv2.THRESH_BINARY


def threshold(image: np.ndarray, value: float = 127, inverse: bool = False) -> np.ndarray:
    """Global threshold: foreground where gray > ``value`` (``inverse``: where gray <= value)."""
    gray = pp.to_gray(image)
    if isinstance(value, bool) or not isinstance(value, int | float) or not 0 <= value <= 255:
        raise ValueError(f"value must be a number in [0, 255], got {value!r}")
    return cv2.threshold(gray, value, 255, _binary_type(inverse))[1]


def otsu(image: np.ndarray, inverse: bool = False) -> np.ndarray:
    """Global threshold chosen by Otsu's method (assumes a roughly bimodal histogram)."""
    return otsu_with_value(image, inverse)[0]


def otsu_with_value(image: np.ndarray, inverse: bool = False) -> tuple[np.ndarray, float]:
    """Like ``otsu`` but also return the threshold value Otsu selected."""
    gray = pp.to_gray(image)
    value, mask = cv2.threshold(gray, 0, 255, _binary_type(inverse) | cv2.THRESH_OTSU)
    return mask, float(value)


def adaptive(
    image: np.ndarray,
    block_size: int = 31,
    c: float = 5.0,
    method: str = "gaussian",
    inverse: bool = False,
) -> np.ndarray:
    """Local threshold: foreground where gray > (local weighted mean - ``c``).

    ``block_size`` is the odd neighbourhood size. Regions larger than the block look locally
    uniform, so their interiors may drop out; pick a block larger than the objects, or close
    the mask afterwards.
    """
    gray = pp.to_gray(image)
    _check_odd_ksize(block_size, minimum=3)
    if method not in _ADAPTIVE_METHODS:
        raise ValueError(f"Unknown method {method!r}; use {sorted(_ADAPTIVE_METHODS)}")
    if isinstance(c, bool) or not isinstance(c, int | float):
        raise ValueError(f"c must be a number, got {c!r}")
    return cv2.adaptiveThreshold(
        gray, 255, _ADAPTIVE_METHODS[method], _binary_type(inverse), block_size, c
    )


def _check_hsv_bound(name: str, bound: Sequence[int]) -> None:
    limits = (179, 255, 255)  # OpenCV 8-bit hue is 0..179
    if (
        not isinstance(bound, Sequence)
        or len(bound) != 3
        or any(isinstance(v, bool) or not isinstance(v, int) for v in bound)
        or any(not 0 <= v <= hi for v, hi in zip(bound, limits, strict=True))
    ):
        raise ValueError(f"{name} must be 3 integers H<=179, S<=255, V<=255, got {bound!r}")


def hsv_range(image: np.ndarray, lower: Sequence[int], upper: Sequence[int]) -> np.ndarray:
    """Foreground where the BGR pixel's HSV lies within [``lower``, ``upper``] (inclusive).

    Hue is OpenCV's 0..179. If ``lower`` hue > ``upper`` hue the range wraps through 0,
    e.g. red: ``lower=[170, 100, 50], upper=[10, 255, 255]``.
    """
    _check_image(image)
    if image.ndim != 3:
        raise ValueError("hsv_range needs a BGR (H, W, 3) image")
    _check_hsv_bound("lower", lower)
    _check_hsv_bound("upper", upper)
    if lower[1] > upper[1] or lower[2] > upper[2]:
        raise ValueError(f"S and V lower bounds must not exceed upper: {lower} > {upper}")
    hsv = cv2.cvtColor(image, cv2.COLOR_BGR2HSV)
    lo, hi = np.array(lower, np.uint8), np.array(upper, np.uint8)
    if lower[0] <= upper[0]:
        return cv2.inRange(hsv, lo, hi)
    high_part = cv2.inRange(hsv, lo, np.array([179, upper[1], upper[2]], np.uint8))
    low_part = cv2.inRange(hsv, np.array([0, lower[1], lower[2]], np.uint8), hi)
    return cv2.bitwise_or(high_part, low_part)


def apply_mask(image: np.ndarray, mask: np.ndarray) -> np.ndarray:
    """Keep ``image`` pixels where ``mask`` is non-zero; set the rest to 0."""
    _check_image(image)
    _check_mask(mask)
    if mask.shape != image.shape[:2]:
        raise ValueError(f"mask shape {mask.shape} does not match image {image.shape[:2]}")
    return cv2.bitwise_and(image, image, mask=mask)


def _morph(op: str, mask: np.ndarray, ksize: int, shape: str, iterations: int) -> np.ndarray:
    _check_mask(mask)
    _check_odd_ksize(ksize)
    if shape not in _KERNEL_SHAPES:
        raise ValueError(f"Unknown kernel shape {shape!r}; use {sorted(_KERNEL_SHAPES)}")
    if isinstance(iterations, bool) or not isinstance(iterations, int) or iterations < 1:
        raise ValueError(f"iterations must be an integer >= 1, got {iterations!r}")
    kernel = cv2.getStructuringElement(_KERNEL_SHAPES[shape], (ksize, ksize))
    # Default border (morphologyDefaultBorderValue): the image edge neither erodes nor grows
    # foreground, so objects touching the edge keep their size.
    return cv2.morphologyEx(mask, _MORPH_OPS[op], kernel, iterations=iterations)


def erode(
    mask: np.ndarray, ksize: int = 3, shape: str = "ellipse", iterations: int = 1
) -> np.ndarray:
    """Shrink foreground; removes specks smaller than the kernel."""
    return _morph("erode", mask, ksize, shape, iterations)


def dilate(
    mask: np.ndarray, ksize: int = 3, shape: str = "ellipse", iterations: int = 1
) -> np.ndarray:
    """Grow foreground; fills holes and gaps smaller than the kernel."""
    return _morph("dilate", mask, ksize, shape, iterations)


def opening(
    mask: np.ndarray, ksize: int = 3, shape: str = "ellipse", iterations: int = 1
) -> np.ndarray:
    """Erode then dilate: removes small foreground noise, keeps the size of larger regions."""
    return _morph("open", mask, ksize, shape, iterations)


def closing(
    mask: np.ndarray, ksize: int = 3, shape: str = "ellipse", iterations: int = 1
) -> np.ndarray:
    """Dilate then erode: fills small holes and gaps, keeps the size of larger regions."""
    return _morph("close", mask, ksize, shape, iterations)


def mask_iou(predicted: np.ndarray, truth: np.ndarray) -> float:
    """Intersection over union of two masks (non-zero = foreground). Both empty -> 1.0."""
    _check_mask(predicted, "predicted")
    _check_mask(truth, "truth")
    if predicted.shape != truth.shape:
        raise ValueError(f"Mask shapes differ: {predicted.shape} vs {truth.shape}")
    p, t = predicted > 0, truth > 0
    union = np.count_nonzero(p | t)
    return 1.0 if union == 0 else np.count_nonzero(p & t) / union


OPERATIONS: dict[str, Callable[..., np.ndarray]] = {
    **pp.OPERATIONS,
    "threshold": threshold,
    "otsu": otsu,
    "adaptive": adaptive,
    "hsv_range": hsv_range,
    "erode": erode,
    "dilate": dilate,
    "open": opening,
    "close": closing,
}
