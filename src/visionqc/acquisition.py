"""Image acquisition: load images, iterate folders, read video files and cameras.

All inputs are treated as untrusted: files are size-checked before decoding and
decode failures raise clear errors instead of OpenCV's silent ``None``.
"""

import logging
from collections.abc import Iterator
from pathlib import Path

import cv2
import numpy as np

logger = logging.getLogger(__name__)

IMAGE_EXTENSIONS = frozenset({".png", ".jpg", ".jpeg", ".bmp", ".tif", ".tiff"})
DEFAULT_MAX_BYTES = 100 * 1024 * 1024  # 100 MiB per image file


def load_image(
    path: str | Path, grayscale: bool = False, max_bytes: int = DEFAULT_MAX_BYTES
) -> np.ndarray:
    """Load an image as a uint8 array: (H, W, 3) BGR, or (H, W) if ``grayscale``.

    Reads bytes and decodes with ``cv2.imdecode`` so non-ASCII Windows paths work and the
    file size is checked before decoding. Decoded pixel count is additionally capped by
    OpenCV's ``OPENCV_IO_MAX_IMAGE_PIXELS`` limit.

    Raises:
        FileNotFoundError: path does not exist.
        ValueError: path is not a file, is empty, too large, or cannot be decoded.
    """
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"Image not found: {path}")
    if not path.is_file():
        raise ValueError(f"Not a file: {path}")
    size = path.stat().st_size
    if size == 0:
        raise ValueError(f"Image file is empty: {path}")
    if size > max_bytes:
        raise ValueError(f"Image file too large ({size} bytes > {max_bytes}): {path}")

    flag = cv2.IMREAD_GRAYSCALE if grayscale else cv2.IMREAD_COLOR
    image = cv2.imdecode(np.frombuffer(path.read_bytes(), dtype=np.uint8), flag)
    if image is None or image.size == 0:
        raise ValueError(f"Cannot decode image (corrupted or unsupported format): {path}")
    return image


def iter_images(
    folder: str | Path, grayscale: bool = False, extensions: frozenset[str] = IMAGE_EXTENSIONS
) -> Iterator[tuple[Path, np.ndarray]]:
    """Yield ``(path, image)`` for image files in ``folder`` (non-recursive, sorted by name).

    Files that fail to load are logged as warnings and skipped, so one bad file does not
    stop a batch.
    """
    folder = Path(folder)
    if not folder.is_dir():
        raise NotADirectoryError(f"Not a directory: {folder}")
    for path in sorted(folder.iterdir()):
        if not path.is_file() or path.suffix.lower() not in extensions:
            continue
        try:
            yield path, load_image(path, grayscale=grayscale)
        except (OSError, ValueError) as exc:
            logger.warning("Skipping %s: %s", path, exc)


def _open_capture(source: str | Path | int) -> cv2.VideoCapture:
    """Open a video file path or a camera index. Rejects anything else (URLs, pipelines)."""
    if isinstance(source, bool) or (isinstance(source, int) and source < 0):
        raise ValueError(f"Invalid camera index: {source!r}")
    if not isinstance(source, int):
        path = Path(source)
        if not path.is_file():
            raise FileNotFoundError(f"Video file not found: {path}")
        source = str(path)
    cap = cv2.VideoCapture(source)
    if not cap.isOpened():
        cap.release()
        raise ValueError(f"Cannot open video source: {source!r}")
    return cap


def iter_frames(source: str | Path | int, max_frames: int | None = None) -> Iterator[np.ndarray]:
    """Yield BGR frames from a video file or camera index until the stream ends.

    The same interface serves files and cameras. For a camera, pass ``max_frames`` or stop
    iterating yourself; the device is released when the generator is closed.
    """
    cap = _open_capture(source)
    try:
        count = 0
        while max_frames is None or count < max_frames:
            ok, frame = cap.read()
            if not ok:
                break
            count += 1
            yield frame
    finally:
        cap.release()


def video_info(source: str | Path | int) -> dict[str, float | int]:
    """Return container/driver metadata: width, height, fps, frame_count.

    These values are reported by the backend, not measured: fps may be 0 and frame_count
    may be approximate or meaningless (cameras).
    """
    cap = _open_capture(source)
    try:
        return {
            "width": int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)),
            "height": int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT)),
            "fps": float(cap.get(cv2.CAP_PROP_FPS)),
            "frame_count": int(cap.get(cv2.CAP_PROP_FRAME_COUNT)),
        }
    finally:
        cap.release()


def show(image: np.ndarray, title: str = "VisionQC", wait_ms: int = 0) -> int:
    """Show a gray or BGR image in an OpenCV window; return the pressed key code (-1 if none)."""
    if not isinstance(image, np.ndarray) or image.ndim not in (2, 3) or image.size == 0:
        raise ValueError("show() expects a non-empty 2-D (gray) or 3-D (BGR) array")
    cv2.imshow(title, image)
    key = cv2.waitKey(wait_ms)
    cv2.destroyWindow(title)
    return key
