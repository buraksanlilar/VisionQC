"""Golden-sample inspection: compare an image with a known-good reference.

Pipeline (``inspect``): register the image to the golden sample (``registration.align``),
mask the area both images cover and the regions of interest, match brightness and contrast,
compute a difference map, threshold it and extract defect regions.

Difference methods (all return uint8 maps, higher = more different):

- ``absdiff``: ``|image - golden|`` after Gaussian smoothing.
- ``tolerance``: distance of each image pixel from the range ``[min, max]`` of the golden
  sample in its 3x3 neighbourhood (grey-level erosion/dilation). Sub-pixel misalignment
  moves an edge within that range, so it is not reported.
- ``ssim``: ``(1 - SSIM) * 127.5`` with a Gaussian window; sensitive to structure rather
  than absolute level.

Golden samples are stored as PNG plus JSON metadata (regions of interest). Thresholds and
measured behaviour on synthetic defects are in ``docs/algorithms/golden_sample.md``.
"""

import inspect as _inspect
import json
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

import cv2
import numpy as np

from visionqc import detection as det
from visionqc import preprocessing as pp
from visionqc import registration as rg
from visionqc.acquisition import load_image

METHODS = ("absdiff", "tolerance", "ssim")
_MAX_JSON_BYTES = 1_000_000

Roi = tuple[int, int, int, int]  # x, y, w, h


@dataclass(frozen=True)
class Defect:
    """A region that differs from the golden sample (golden-sample pixel coordinates)."""

    bbox: Roi
    area: int  # pixels above the threshold
    centroid: tuple[float, float]
    score: int  # maximum difference value in the region (0..255)


@dataclass(frozen=True)
class InspectionResult:
    """``difference`` and ``aligned`` are in the golden frame; ``valid`` marks the inspected
    pixels (inside the ROIs, covered by the aligned image, away from its border)."""

    defects: tuple[Defect, ...]
    difference: np.ndarray
    aligned: np.ndarray
    valid: np.ndarray
    inliers: int | None  # registration inliers, None when alignment was skipped


def _check_rois(rois: Sequence[Roi], shape: tuple[int, int]) -> None:
    h, w = shape
    for r in rois:
        if len(r) != 4 or any(isinstance(v, bool) or not isinstance(v, int) for v in r):
            raise ValueError(f"ROI must be (x, y, w, h) integers, got {r!r}")
        x, y, rw, rh = r
        if rw < 1 or rh < 1 or x < 0 or y < 0 or x + rw > w or y + rh > h:
            raise ValueError(f"ROI {r!r} is empty or outside the {w}x{h} image")


def roi_mask(shape: tuple[int, int], rois: Sequence[Roi] = ()) -> np.ndarray:
    """Mask (0/255) of the regions of interest; no ROIs means the whole image."""
    _check_rois(rois, shape)
    if not rois:
        return np.full(shape, 255, np.uint8)
    mask = np.zeros(shape, np.uint8)
    for x, y, w, h in rois:
        mask[y : y + h, x : x + w] = 255
    return mask


def save_golden(folder: str | Path, image: np.ndarray, rois: Sequence[Roi] = ()) -> None:
    """Store a golden sample as ``golden.png`` + ``golden.json`` (size and ROIs)."""
    pp._check_image(image)
    _check_rois(rois, image.shape[:2])
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    if not cv2.imwrite(str(folder / "golden.png"), image):
        raise OSError(f"could not write {folder / 'golden.png'}")
    channels = 1 if image.ndim == 2 else 3
    meta = {"size": list(image.shape[:2]), "channels": channels, "rois": [list(r) for r in rois]}
    (folder / "golden.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")


def load_golden(folder: str | Path) -> tuple[np.ndarray, tuple[Roi, ...]]:
    """Load and validate a golden sample written by ``save_golden``."""
    folder = Path(folder)
    meta_path = folder / "golden.json"
    if meta_path.stat().st_size > _MAX_JSON_BYTES:
        raise ValueError(f"{meta_path} is larger than {_MAX_JSON_BYTES} bytes")
    try:
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        size = tuple(int(v) for v in meta["size"])
        channels = int(meta["channels"])
        rois = tuple(tuple(r) for r in meta["rois"])
    except (json.JSONDecodeError, KeyError, TypeError, ValueError) as exc:
        raise ValueError(f"{meta_path} is not a valid golden sample file: {exc}") from exc
    if channels not in (1, 3):
        raise ValueError(f"{meta_path}: channels must be 1 or 3, got {channels}")
    image = load_image(folder / "golden.png", grayscale=channels == 1)
    if size != image.shape[:2]:
        raise ValueError(f"{meta_path}: size {size} does not match the image {image.shape[:2]}")
    _check_rois(rois, image.shape[:2])
    return image, rois  # type: ignore[return-value]


def normalize_intensity(image: np.ndarray, reference: np.ndarray, mask: np.ndarray) -> np.ndarray:
    """Linear gain/offset so ``image`` has the mean and standard deviation of ``reference``
    over ``mask`` (gray uint8 in and out). Defects inside the mask bias the fit slightly."""
    a, b = pp.to_gray(image).astype(np.float32), pp.to_gray(reference).astype(np.float32)
    sel = mask > 0
    if not sel.any():
        raise ValueError("mask is empty")
    sa, sb = a[sel].std(), b[sel].std()
    gain = sb / sa if sa > 0 else 1.0
    out = (a - a[sel].mean()) * gain + b[sel].mean()
    return np.clip(np.rint(out), 0, 255).astype(np.uint8)


def ssim_map(a: np.ndarray, b: np.ndarray, sigma: float = 1.5) -> np.ndarray:
    """Local structural similarity (Wang et al. 2004) with a Gaussian window, float32 map."""
    x, y = pp.to_gray(a).astype(np.float32), pp.to_gray(b).astype(np.float32)
    if x.shape != y.shape:
        raise ValueError(f"images differ in size: {x.shape} vs {y.shape}")
    c1, c2 = (0.01 * 255) ** 2, (0.03 * 255) ** 2

    def blur(v: np.ndarray) -> np.ndarray:
        return cv2.GaussianBlur(v, (0, 0), sigma)

    mx, my = blur(x), blur(y)
    vx, vy, cxy = blur(x * x) - mx * mx, blur(y * y) - my * my, blur(x * y) - mx * my
    return ((2 * mx * my + c1) * (2 * cxy + c2)) / ((mx * mx + my * my + c1) * (vx + vy + c2))


def difference_map(
    golden: np.ndarray, image: np.ndarray, method: str = "tolerance", sigma: float = 1.0
) -> np.ndarray:
    """Difference of two aligned, same-size gray images (uint8, higher = more different).

    ``sigma`` is the Gaussian smoothing applied to both first (absdiff, tolerance) or the
    SSIM window (ssim); 0 disables smoothing for absdiff/tolerance.
    """
    if method not in METHODS:
        raise ValueError(f"Unknown method {method!r}; use {list(METHODS)}")
    if sigma < 0 or (method == "ssim" and sigma == 0):
        raise ValueError(f"sigma must be >= 0 (> 0 for ssim), got {sigma!r}")
    g, t = pp.to_gray(golden), pp.to_gray(image)
    if g.shape != t.shape:
        raise ValueError(f"images differ in size: {g.shape} vs {t.shape}")
    if method == "ssim":
        return np.clip(np.rint((1 - ssim_map(g, t, sigma)) * 127.5), 0, 255).astype(np.uint8)
    if sigma > 0:
        g = cv2.GaussianBlur(g, (0, 0), sigma)
        t = cv2.GaussianBlur(t, (0, 0), sigma)
    if method == "absdiff":
        return cv2.absdiff(g, t)
    kernel = np.ones((3, 3), np.uint8)
    above = cv2.subtract(t, cv2.dilate(g, kernel))  # saturating: negative -> 0
    below = cv2.subtract(cv2.erode(g, kernel), t)
    return cv2.max(above, below)


def extract_defects(
    difference: np.ndarray,
    threshold: int = 20,
    min_area: int = 12,
    mask: np.ndarray | None = None,
    close_ksize: int = 5,
) -> tuple[Defect, ...]:
    """Regions where ``difference`` >= ``threshold``, closed with a ``close_ksize`` square
    (joins fragments of one defect), with at least ``min_area`` pixels, largest first."""
    pp._check_image(difference)
    if not 0 < threshold <= 255:
        raise ValueError(f"threshold must be in (0, 255], got {threshold!r}")
    binary = np.where(difference >= threshold, 255, 0).astype(np.uint8)
    if mask is not None:
        binary &= mask
    if close_ksize > 1:
        binary = cv2.morphologyEx(binary, cv2.MORPH_CLOSE, np.ones((close_ksize,) * 2, np.uint8))
    binary = det.remove_small(binary, min_area)
    n, labels, stats, centroids = cv2.connectedComponentsWithStats(binary, connectivity=8)
    defects = []
    for i in range(1, n):
        x, y, w, h, area = (int(v) for v in stats[i])
        region = labels[y : y + h, x : x + w] == i
        score = int(difference[y : y + h, x : x + w][region].max())
        cx, cy = centroids[i]
        defects.append(Defect((x, y, w, h), area, (float(cx), float(cy)), score))
    return tuple(sorted(defects, key=lambda d: -d.area))


def inspect(
    image: np.ndarray,
    golden: np.ndarray,
    rois: Sequence[Roi] = (),
    method: str = "tolerance",
    threshold: int = 20,
    min_area: int = 12,
    sigma: float = 1.0,
    margin: int = 6,
    align: bool = True,
    normalize: bool = True,
) -> InspectionResult:
    """Compare ``image`` with ``golden`` and return defect regions in the golden frame.

    ``margin`` pixels along the border of the aligned image are ignored (interpolation and
    registration error are largest there). ``align=False`` assumes the images are already
    registered. Registration failures raise ``ValueError`` (see ``registration.align``).
    """
    pp._check_image(golden)
    pp._check_image(image)
    g = pp.to_gray(golden)
    shape = g.shape
    if align:
        reg = rg.align(image, g)
        aligned, inliers = pp.to_gray(reg.aligned), reg.inliers
        coverage = cv2.warpPerspective(
            np.full(image.shape[:2], 255, np.uint8), reg.homography, shape[::-1],
            flags=cv2.INTER_NEAREST,
        )  # fmt: skip
    else:
        if image.shape[:2] != shape:
            raise ValueError(f"image {image.shape[:2]} and golden {shape} differ in size")
        aligned, inliers = pp.to_gray(image), None
        coverage = np.full(shape, 255, np.uint8)
    coverage[[0, -1], :] = 0  # so the margin erosion also trims the golden frame border
    coverage[:, [0, -1]] = 0
    if margin > 0:
        coverage = cv2.erode(coverage, np.ones((2 * margin + 1,) * 2, np.uint8))
    valid = coverage & roi_mask(shape, rois)
    if normalize:
        aligned = normalize_intensity(aligned, g, valid)
    difference = difference_map(g, aligned, method, sigma)
    difference[valid == 0] = 0
    defects = extract_defects(difference, threshold, min_area, valid)
    return InspectionResult(defects, difference, aligned, valid, inliers)


def load_config(path: str | Path) -> dict:
    """Read ``inspect`` keyword arguments (method, threshold, ...) from a JSON object."""
    p = Path(path)
    if p.stat().st_size > _MAX_JSON_BYTES:
        raise ValueError(f"{p} is larger than {_MAX_JSON_BYTES} bytes")
    try:
        config = json.loads(p.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ValueError(f"{p} is not valid JSON: {exc}") from exc
    if not isinstance(config, dict):
        raise ValueError(f"{p} must contain a JSON object")
    allowed = set(_inspect.signature(inspect).parameters) - {"image", "golden"}
    unknown = set(config) - allowed
    if unknown:
        raise ValueError(f"{p}: unknown keys {sorted(unknown)}; allowed {sorted(allowed)}")
    if "rois" in config:
        config["rois"] = [tuple(r) for r in config["rois"]]
    return config


def annotate_defects(result: InspectionResult) -> np.ndarray:
    """BGR image: aligned image with the difference heat map blended in and defect boxes.

    The heat map opacity grows with the difference (full at 64), so low-level noise stays
    nearly invisible.
    """
    base = cv2.cvtColor(result.aligned, cv2.COLOR_GRAY2BGR).astype(np.float32)
    heat = cv2.applyColorMap(result.difference, cv2.COLORMAP_JET).astype(np.float32)
    alpha = np.clip(result.difference.astype(np.float32) / 64, 0, 1)[..., None] * 0.7
    out = np.rint(base * (1 - alpha) + heat * alpha).astype(np.uint8)
    for i, d in enumerate(result.defects):
        x, y, w, h = d.bbox
        cv2.rectangle(out, (x - 2, y - 2), (x + w + 1, y + h + 1), (0, 0, 255), 1)
        cv2.putText(out, str(i), (x, max(y - 4, 10)), cv2.FONT_HERSHEY_SIMPLEX, 0.4,
                    (0, 0, 255), 1)  # fmt: skip
    return out
