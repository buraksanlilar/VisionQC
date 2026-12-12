"""Phase 02 demo: preprocess a synthetic noisy, low-contrast image and save comparisons.

Usage:
    python examples/preprocessing_demo.py                        # writes PNGs to a temp dir
    python examples/preprocessing_demo.py --out results --show
    python examples/preprocessing_demo.py --config my.json --image part.png
"""

import argparse
import tempfile
from pathlib import Path

import cv2
import numpy as np

from visionqc import preprocessing as pp
from visionqc.acquisition import load_image, show

DEFAULT_CONFIG = Path(__file__).with_name("preprocessing.json")


def make_synthetic() -> tuple[np.ndarray, np.ndarray]:
    """Return (clean, degraded) gray images: dim, low contrast, Gaussian + salt-and-pepper noise."""
    rng = np.random.default_rng(seed=0)
    clean = np.full((240, 320), 90, dtype=np.uint8)
    cv2.circle(clean, (100, 120), 50, 140, -1)
    cv2.rectangle(clean, (190, 70), (280, 170), 120, -1)
    noisy = np.clip(clean + rng.normal(0, 12, clean.shape), 0, 255).astype(np.uint8)
    mask = rng.random(clean.shape)
    noisy[mask < 0.01] = 0
    noisy[mask > 0.99] = 255
    return clean, noisy


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG, help="pipeline JSON")
    parser.add_argument("--image", type=Path, help="input image instead of the synthetic one")
    parser.add_argument("--out", type=Path, help="output folder (default: temp dir)")
    parser.add_argument("--show", action="store_true", help="display the comparisons")
    args = parser.parse_args()

    if args.image:
        clean, src = None, load_image(args.image)
    else:
        clean, src = make_synthetic()

    singles = {
        "gaussian k5": pp.gaussian_blur(src, ksize=5),
        "median k3": pp.median_blur(src, ksize=3),
        "bilateral": pp.bilateral_filter(src),
        "nl-means": pp.denoise(src),
        "equalize": pp.equalize_hist(src),
        "clahe": pp.clahe(src),
    }
    result = pp.apply_pipeline(src, pp.load_pipeline(args.config))

    if clean is not None:  # PSNR against the known clean image (synthetic input only)
        print("PSNR vs clean (dB, higher is closer):")
        print(f"  {'input':12s} {cv2.PSNR(clean, src):6.2f}")
        for name, img in singles.items():
            print(f"  {name:12s} {cv2.PSNR(clean, img):6.2f}")
        print(
            "  (equalize/clahe change intensities on purpose, so their PSNR is not a quality score)"
        )

    filters = pp.side_by_side([src, *list(singles.values())[:4]], ["input", *list(singles)[:4]])
    contrast = pp.side_by_side(
        [src, singles["equalize"], singles["clahe"], result],
        ["input", "equalize", "clahe", f"pipeline: {args.config.name}"],
    )

    with tempfile.TemporaryDirectory() as tmp:
        out = args.out or Path(tmp)
        out.mkdir(parents=True, exist_ok=True)
        for name, img in (("filters.png", filters), ("contrast.png", contrast)):
            cv2.imwrite(str(out / name), img)
            print(f"Saved {out / name}" + ("" if args.out else " (temp, deleted on exit)"))
        if args.show:
            show(filters, "filters")
            show(contrast, "contrast")


if __name__ == "__main__":
    main()
