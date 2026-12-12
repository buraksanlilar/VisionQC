"""Phase 04 demo: detect, count and annotate objects on synthetic scenes with known counts.

Each scene places random shapes (discs, rectangles, rotated rectangles, triangles, washers with
a hole) in a grid so they never touch, then adds an illumination gradient, Gaussian noise and
salt-and-pepper specks. The JSON pipeline turns it into a mask; ``find_objects`` counts it.
A final scene with touching discs shows that touching objects merge into one.

Usage:
    python examples/detection_demo.py                     # writes PNGs to a temp dir
    python examples/detection_demo.py --out results --show --scenes 20
    python examples/detection_demo.py --image part.png    # pipeline + annotation only
"""

import argparse
import tempfile
from pathlib import Path

import cv2
import numpy as np

from visionqc import detection as det
from visionqc import preprocessing as pp
from visionqc import segmentation as seg
from visionqc.acquisition import load_image, show

DEFAULT_CONFIG = Path(__file__).with_name("detection.json")
ROWS, COLS, CELL = 4, 5, 80
SHAPES = ("disc", "rect", "rotated", "triangle", "washer")


def make_scene(rng: np.random.Generator) -> tuple[np.ndarray, int, int]:
    """Return (gray image, object count, total hole count) for one random scene."""
    img = np.full((ROWS * CELL, COLS * CELL), 40, np.uint8)
    count = holes = 0
    for r in range(ROWS):
        for c in range(COLS):
            if rng.random() < 0.3:  # empty cell
                continue
            cx, cy = c * CELL + CELL // 2, r * CELL + CELL // 2
            shape = SHAPES[rng.integers(len(SHAPES))]
            value = int(rng.integers(150, 230))
            size = int(rng.integers(18, 30))  # half-size; cells are 80 px, so no touching
            if shape == "disc":
                cv2.circle(img, (cx, cy), size, value, -1)
            elif shape == "rect":
                cv2.rectangle(
                    img, (cx - size, cy - size // 2), (cx + size, cy + size // 2), value, -1
                )
            elif shape == "rotated":
                box = cv2.boxPoints(((cx, cy), (2 * size, size), float(rng.integers(10, 80))))
                cv2.fillPoly(img, [box.round().astype(np.int32)], value)
            elif shape == "triangle":
                pts = np.array([[cx, cy - size], [cx - size, cy + size], [cx + size, cy + size]])
                cv2.fillPoly(img, [pts.astype(np.int32)], value)
            else:  # washer: disc with a centred hole
                cv2.circle(img, (cx, cy), size, value, -1)
                cv2.circle(img, (cx, cy), size // 2, 40, -1)
                holes += 1
            count += 1
    return img, count, holes


def degrade(img: np.ndarray, rng: np.random.Generator) -> np.ndarray:
    field = np.linspace(0.75, 1.15, img.shape[1])[None, :]
    out = img * field + rng.normal(0, 8, img.shape)
    specks = rng.random(img.shape)
    out[specks < 0.002] = 0
    out[specks > 0.998] = 255
    return np.clip(out, 0, 255).astype(np.uint8)


def touching_scene() -> tuple[np.ndarray, int]:
    img = np.full((160, 320), 40, np.uint8)
    cv2.circle(img, (80, 80), 40, 200, -1)
    cv2.circle(img, (155, 80), 40, 200, -1)  # overlaps the first disc
    cv2.circle(img, (260, 80), 40, 200, -1)  # separate
    return img, 3


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG, help="pipeline JSON")
    parser.add_argument("--image", type=Path, help="detect objects in this image instead")
    parser.add_argument("--scenes", type=int, default=10, help="number of random scenes")
    parser.add_argument("--out", type=Path, help="output folder (default: temp dir)")
    parser.add_argument("--show", action="store_true", help="display the results")
    args = parser.parse_args()
    steps = pp.load_pipeline(args.config)

    def run(img: np.ndarray) -> tuple[np.ndarray, list[det.DetectedObject]]:
        mask = pp.apply_pipeline(img, steps, det.OPERATIONS)
        return mask, det.find_objects(mask)

    outputs = {}
    if args.image:
        src = load_image(args.image)
        mask, objects = run(src)
        print(f"{args.image.name}: {len(objects)} objects")
        outputs["detection.png"] = pp.side_by_side(
            [src, mask, det.annotate(src, objects)], ["input", "mask", "objects"], height=320
        )
    else:
        rng = np.random.default_rng(seed=0)
        exact = holes_ok = raw_exact = 0
        print(
            f"{'scene':>5s} {'expected':>8s} {'detected':>8s} {'holes exp':>9s} {'holes det':>9s}"
            f" {'raw otsu':>8s}"
        )
        for i in range(args.scenes):
            clean, expected, exp_holes = make_scene(rng)
            img = degrade(clean, rng)
            mask, objects = run(img)
            found_holes = sum(o.holes for o in objects)
            raw = len(det.find_objects(seg.otsu(img)))  # no filtering, for comparison
            exact += len(objects) == expected
            raw_exact += raw == expected
            holes_ok += found_holes == exp_holes
            print(
                f"{i:5d} {expected:8d} {len(objects):8d} {exp_holes:9d} {found_holes:9d} {raw:8d}"
            )
            if i < 3:
                outputs[f"scene_{i}.png"] = pp.side_by_side(
                    [img, det.canny(pp.gaussian_blur(img, 5)), mask, det.annotate(img, objects)],
                    ["input", "canny (blur 5)", "mask", f"expected {expected}"],
                    height=320,
                )
        print(
            f"Exact count: {exact}/{args.scenes} scenes; "
            f"exact hole count: {holes_ok}/{args.scenes}; "
            f"raw otsu exact count: {raw_exact}/{args.scenes}"
        )

        img, expected = touching_scene()
        mask, objects = run(img)
        print(
            f"Touching discs: expected {expected}, detected {len(objects)} (touching objects merge)"
        )
        outputs["touching.png"] = pp.side_by_side(
            [img, det.annotate(img, objects)], ["touching discs", "objects"], height=160
        )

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
