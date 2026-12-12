"""Phase 03 demo: compare segmentation methods across synthetic lighting conditions.

A synthetic scene with a known ground-truth mask is rendered under several lighting
conditions; each method's mask is scored by IoU against the truth. Results are printed and
comparison images saved.

Usage:
    python examples/segmentation_demo.py                         # writes PNGs to a temp dir
    python examples/segmentation_demo.py --out results --show
    python examples/segmentation_demo.py --image part.png        # run the JSON pipeline only
"""

import argparse
import tempfile
from collections.abc import Callable
from pathlib import Path

import cv2
import numpy as np

from visionqc import preprocessing as pp
from visionqc import segmentation as seg
from visionqc.acquisition import load_image, show

DEFAULT_CONFIG = Path(__file__).with_name("segmentation.json")
H, W = 240, 320
RED_LOWER, RED_UPPER = [170, 80, 40], [10, 255, 255]  # hue wraps through 0


def make_scene(background: int = 30) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Return (BGR scene, all-objects truth mask, red-object truth mask) under even light.

    The red disc's gray level is ~88, so ``background=88`` makes it invisible in gray.
    """
    scene = np.full((H, W, 3), background, dtype=np.uint8)
    truth = np.zeros((H, W), np.uint8)
    red = np.zeros((H, W), np.uint8)
    cv2.circle(scene, (80, 120), 45, (40, 40, 200), -1)  # red part
    cv2.circle(red, (80, 120), 45, 255, -1)
    cv2.rectangle(scene, (160, 60), (240, 180), (60, 190, 60), -1)  # green part
    cv2.circle(scene, (285, 60), 15, (200, 200, 200), -1)  # small light part
    cv2.circle(truth, (80, 120), 45, 255, -1)
    cv2.rectangle(truth, (160, 60), (240, 180), 255, -1)
    cv2.circle(truth, (285, 60), 15, 255, -1)
    return scene, truth, red


def lighting_fields() -> dict[str, np.ndarray]:
    """Multiplicative illumination fields (H, W), 1.0 = nominal light."""
    x = np.linspace(0, 1, W)[None, :].repeat(H, 0)
    yy, xx = np.mgrid[0:H, 0:W]
    r = np.hypot(xx - W / 2, yy - H / 2) / np.hypot(W / 2, H / 2)
    return {
        "even": np.ones((H, W)),
        "dim (x0.4)": np.full((H, W), 0.4),
        "bright (x1.6)": np.full((H, W), 1.6),
        "gradient 0.3-1.3": 0.3 + x,
        "spotlight": 1.3 - 0.9 * r,
    }


def render(scene: np.ndarray, field: np.ndarray, rng: np.random.Generator) -> np.ndarray:
    lit = scene.astype(np.float64) * field[:, :, None] + rng.normal(0, 5, scene.shape)
    return np.clip(lit, 0, 255).astype(np.uint8)


METHODS: dict[str, Callable[[np.ndarray], np.ndarray]] = {
    "fixed 127": lambda img: seg.threshold(img, 127),
    "otsu": seg.otsu,
    "adaptive b101 c-8": lambda img: seg.adaptive(img, block_size=101, c=-8),
    "adaptive + close/open": lambda img: seg.opening(
        seg.closing(seg.adaptive(img, block_size=101, c=-8), ksize=7), ksize=5
    ),
}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG, help="pipeline JSON")
    parser.add_argument("--image", type=Path, help="segment this image with the JSON pipeline")
    parser.add_argument("--out", type=Path, help="output folder (default: temp dir)")
    parser.add_argument("--show", action="store_true", help="display the comparisons")
    args = parser.parse_args()
    steps = pp.load_pipeline(args.config)

    if args.image:
        src = load_image(args.image)
        mask = pp.apply_pipeline(src, steps, seg.OPERATIONS)
        outputs = {"pipeline.png": pp.side_by_side([src, mask, seg.apply_mask(src, mask)])}
    else:
        rng = np.random.default_rng(seed=0)
        scene, truth, red = make_scene()
        names = [*METHODS, f"json: {args.config.name}", "hsv red (red only)"]
        print("IoU vs ground truth (1.0 = perfect). Gray methods target all 3 objects;")
        print("hsv red targets the red disc only.\n")
        print(f"{'lighting':18s}" + "".join(f"{n:>26s}" for n in names))
        outputs = {}
        cases = [(name, scene, field) for name, field in lighting_fields().items()]
        iso_scene, _, _ = make_scene(background=88)
        cases.append(("isoluminant bg", iso_scene, lighting_fields()["even"]))
        for light, base, field in cases:
            img = render(base, field, rng)
            masks = [m(img) for m in METHODS.values()]
            masks.append(pp.apply_pipeline(img, steps, seg.OPERATIONS))
            hsv = seg.hsv_range(img, RED_LOWER, RED_UPPER)
            scores = [seg.mask_iou(m, truth) for m in masks] + [seg.mask_iou(hsv, red)]
            print(f"{light:18s}" + "".join(f"{s:26.3f}" for s in scores))
            fname = "lighting_" + "".join(c if c.isalnum() else "_" for c in light) + ".png"
            outputs[fname] = pp.side_by_side([img, *masks, hsv], [light, *names], height=180)

    with tempfile.TemporaryDirectory() as tmp:
        out = args.out or Path(tmp)
        out.mkdir(parents=True, exist_ok=True)
        for name, img in outputs.items():
            cv2.imwrite(str(out / name), img)
            print(f"Saved {out / name}" + ("" if args.out else " (temp, deleted on exit)"))
        if args.show:
            for name, img in outputs.items():
                show(img, name)


if __name__ == "__main__":
    main()
