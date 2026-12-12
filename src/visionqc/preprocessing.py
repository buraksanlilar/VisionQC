"""Image preprocessing: color conversion, resizing, filtering, contrast and denoising.

Every operation is a plain function ``f(image, **params) -> image`` on uint8 arrays
(BGR ``(H, W, 3)`` or gray ``(H, W)``). A pipeline is data: a list of
``{"op": name, **params}`` steps, usually loaded from a JSON file, so parameters are tuned
without touching code.
"""

import json
from collections.abc import Callable, Sequence
from pathlib import Path
from typing import Any

import cv2
import numpy as np

_INTERPOLATIONS = {
    "nearest": cv2.INTER_NEAREST,
    "linear": cv2.INTER_LINEAR,
    "cubic": cv2.INTER_CUBIC,
    "area": cv2.INTER_AREA,
}
MAX_CONFIG_BYTES = 1024 * 1024  # a pipeline config is tiny; refuse anything large
MAX_OUTPUT_PIXELS = 100_000_000  # guards resize against configs that would exhaust memory


def _check_image(image: np.ndarray) -> None:
    if not isinstance(image, np.ndarray) or image.size == 0:
        raise ValueError("Expected a non-empty NumPy array")
    if image.dtype != np.uint8:
        raise ValueError(f"Expected dtype uint8, got {image.dtype}")
    if not (image.ndim == 2 or (image.ndim == 3 and image.shape[2] == 3)):
        raise ValueError(f"Expected gray (H, W) or BGR (H, W, 3) image, got shape {image.shape}")


def _check_odd_ksize(ksize: int, minimum: int = 1) -> None:
    if isinstance(ksize, bool) or not isinstance(ksize, int) or ksize < minimum or ksize % 2 == 0:
        raise ValueError(f"Kernel size must be an odd integer >= {minimum}, got {ksize!r}")


def _check_positive(name: str, value: float) -> None:
    if isinstance(value, bool) or not isinstance(value, int | float) or value <= 0:
        raise ValueError(f"{name} must be a positive number, got {value!r}")


def to_gray(image: np.ndarray) -> np.ndarray:
    """Convert BGR to single-channel gray; gray input is returned as a copy."""
    _check_image(image)
    return image.copy() if image.ndim == 2 else cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)


def resize(
    image: np.ndarray,
    width: int | None = None,
    height: int | None = None,
    scale: float | None = None,
    interpolation: str = "area",
) -> np.ndarray:
    """Resize by ``scale``, or to ``width``/``height`` (one given keeps the aspect ratio).

    ``area`` suits downscaling; ``linear``/``cubic`` suit upscaling.
    """
    _check_image(image)
    if interpolation not in _INTERPOLATIONS:
        raise ValueError(f"Unknown interpolation {interpolation!r}; use {sorted(_INTERPOLATIONS)}")
    h, w = image.shape[:2]
    if scale is not None:
        if width is not None or height is not None:
            raise ValueError("Give either scale or width/height, not both")
        _check_positive("scale", scale)
        size = (round(w * scale), round(h * scale))
    elif width is None and height is None:
        raise ValueError("Give scale, width or height")
    else:
        for name, value in (("width", width), ("height", height)):
            if value is not None and (not isinstance(value, int) or isinstance(value, bool)):
                raise ValueError(f"{name} must be an integer, got {value!r}")
        if width is None:
            width = round(w * height / h)
        elif height is None:
            height = round(h * width / w)
        size = (width, height)
    if min(size) < 1:
        raise ValueError(f"Target size must be at least 1x1, got {size[0]}x{size[1]}")
    if size[0] * size[1] > MAX_OUTPUT_PIXELS:
        raise ValueError(f"Target size {size[0]}x{size[1]} exceeds {MAX_OUTPUT_PIXELS} pixels")
    return cv2.resize(image, size, interpolation=_INTERPOLATIONS[interpolation])


def gaussian_blur(image: np.ndarray, ksize: int = 5, sigma: float = 0.0) -> np.ndarray:
    """Gaussian smoothing. ``sigma=0`` lets OpenCV derive sigma from ``ksize``."""
    _check_image(image)
    _check_odd_ksize(ksize)
    if sigma < 0:
        raise ValueError(f"sigma must be >= 0, got {sigma!r}")
    return cv2.GaussianBlur(image, (ksize, ksize), sigma)


def median_blur(image: np.ndarray, ksize: int = 5) -> np.ndarray:
    """Median filter: removes salt-and-pepper noise while keeping edges sharper than Gaussian."""
    _check_image(image)
    _check_odd_ksize(ksize, minimum=3)
    return cv2.medianBlur(image, ksize)


def bilateral_filter(
    image: np.ndarray, diameter: int = 9, sigma_color: float = 75.0, sigma_space: float = 75.0
) -> np.ndarray:
    """Edge-preserving smoothing; slow for large ``diameter`` (> 9 is rarely worth it)."""
    _check_image(image)
    if isinstance(diameter, bool) or not isinstance(diameter, int) or diameter < 1:
        raise ValueError(f"diameter must be an integer >= 1, got {diameter!r}")
    _check_positive("sigma_color", sigma_color)
    _check_positive("sigma_space", sigma_space)
    return cv2.bilateralFilter(image, diameter, sigma_color, sigma_space)


def _on_luminance(image: np.ndarray, func: Callable[[np.ndarray], np.ndarray]) -> np.ndarray:
    """Apply ``func`` to gray images directly, to the L channel of LAB for BGR (keeps hue)."""
    if image.ndim == 2:
        return func(image)
    lab = cv2.cvtColor(image, cv2.COLOR_BGR2LAB)
    lab[:, :, 0] = func(lab[:, :, 0])
    return cv2.cvtColor(lab, cv2.COLOR_LAB2BGR)


def equalize_hist(image: np.ndarray) -> np.ndarray:
    """Global histogram equalization (luminance only for color images)."""
    _check_image(image)
    return _on_luminance(image, cv2.equalizeHist)


def clahe(image: np.ndarray, clip_limit: float = 2.0, tile_grid_size: int = 8) -> np.ndarray:
    """Contrast Limited Adaptive Histogram Equalization (luminance only for color images)."""
    _check_image(image)
    _check_positive("clip_limit", clip_limit)
    if (
        isinstance(tile_grid_size, bool)
        or not isinstance(tile_grid_size, int)
        or tile_grid_size < 1
    ):
        raise ValueError(f"tile_grid_size must be an integer >= 1, got {tile_grid_size!r}")
    op = cv2.createCLAHE(clipLimit=clip_limit, tileGridSize=(tile_grid_size, tile_grid_size))
    return _on_luminance(image, op.apply)


def brightness_contrast(image: np.ndarray, alpha: float = 1.0, beta: float = 0.0) -> np.ndarray:
    """Linear point operation ``alpha * pixel + beta``, rounded and saturated to [0, 255]."""
    _check_image(image)
    if alpha < 0:
        raise ValueError(f"alpha must be >= 0, got {alpha!r}")
    # Not cv2.convertScaleAbs: it takes |x| before saturating, so 0 - 50 becomes 50, not 0.
    out = np.rint(image.astype(np.float32) * alpha + beta)
    return np.clip(out, 0, 255).astype(np.uint8)


def denoise(
    image: np.ndarray, strength: float = 10.0, template_size: int = 7, search_size: int = 21
) -> np.ndarray:
    """Non-local means denoising (strong on Gaussian noise, much slower than blur filters)."""
    _check_image(image)
    _check_positive("strength", strength)
    _check_odd_ksize(template_size, minimum=3)
    _check_odd_ksize(search_size, minimum=3)
    if image.ndim == 2:
        return cv2.fastNlMeansDenoising(image, None, strength, template_size, search_size)
    return cv2.fastNlMeansDenoisingColored(
        image, None, strength, strength, template_size, search_size
    )


OPERATIONS: dict[str, Callable[..., np.ndarray]] = {
    "gray": to_gray,
    "resize": resize,
    "gaussian": gaussian_blur,
    "median": median_blur,
    "bilateral": bilateral_filter,
    "equalize": equalize_hist,
    "clahe": clahe,
    "brightness_contrast": brightness_contrast,
    "denoise": denoise,
}


def apply_pipeline(
    image: np.ndarray,
    steps: Sequence[dict[str, Any]],
    operations: dict[str, Callable[..., np.ndarray]] | None = None,
) -> np.ndarray:
    """Run ``steps`` in order. Each step is ``{"op": name, **params}``.

    ``operations`` maps op names to functions; default ``OPERATIONS``. Pass
    ``visionqc.segmentation.OPERATIONS`` to also allow thresholding and morphology steps.

    Raises:
        ValueError: unknown operation, malformed step, or invalid parameter.
    """
    _check_image(image)
    operations = OPERATIONS if operations is None else operations
    for i, step in enumerate(steps):
        if not isinstance(step, dict) or not isinstance(step.get("op"), str):
            raise ValueError(f"Step {i}: expected an object with a string 'op', got {step!r}")
        params = {k: v for k, v in step.items() if k != "op"}
        func = operations.get(step["op"])
        if func is None:
            raise ValueError(f"Step {i}: unknown op {step['op']!r}; use {sorted(operations)}")
        try:
            image = func(image, **params)
        except TypeError as exc:  # unknown keyword or wrong type compared with a number
            raise ValueError(
                f"Step {i} ({step['op']}): invalid parameters {params}: {exc}"
            ) from exc
        except ValueError as exc:
            raise ValueError(f"Step {i} ({step['op']}): {exc}") from exc
    return image


def load_pipeline(path: str | Path) -> list[dict[str, Any]]:
    """Load pipeline steps from a JSON file: ``{"steps": [{"op": ...}, ...]}``.

    Only structure is checked here; operation names and parameters are validated when the
    pipeline runs (``apply_pipeline``).
    """
    path = Path(path)
    if not path.is_file():
        raise FileNotFoundError(f"Pipeline config not found: {path}")
    if path.stat().st_size > MAX_CONFIG_BYTES:
        raise ValueError(f"Pipeline config too large: {path}")
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, UnicodeDecodeError) as exc:
        raise ValueError(f"Invalid JSON in {path}: {exc}") from exc
    steps = data.get("steps") if isinstance(data, dict) else None
    if not isinstance(steps, list):
        raise ValueError(f"{path}: expected an object with a 'steps' list")
    return steps


def side_by_side(
    images: Sequence[np.ndarray], labels: Sequence[str] | None = None, height: int = 240
) -> np.ndarray:
    """Build one BGR comparison image: each input scaled to ``height``, labelled, left to right."""
    if not images:
        raise ValueError("No images to compare")
    if labels is not None and len(labels) != len(images):
        raise ValueError("labels and images must have the same length")
    panels = []
    for i, img in enumerate(images):
        _check_image(img)
        panel = img if img.ndim == 3 else cv2.cvtColor(img, cv2.COLOR_GRAY2BGR)
        panel = resize(
            panel, height=height, interpolation="area" if panel.shape[0] > height else "linear"
        )
        if labels:
            cv2.rectangle(panel, (0, 0), (panel.shape[1], 22), (0, 0, 0), -1)
            cv2.putText(
                panel, labels[i], (4, 16), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (255, 255, 255), 1
            )
        panels.append(panel)
    return cv2.hconcat(panels)
