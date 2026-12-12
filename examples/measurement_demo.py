"""Phase 05 demo: measure synthetic shapes with known geometry and report the errors.

Shapes are rendered with sub-pixel accuracy (``visionqc.synthetic``), so area, perimeter,
length, width, angle and centre are known analytically. The demo prints measured vs true values,
how the error depends on object size, one centre-to-centre distance, and saves an annotated
measurement image.

Usage:
    python examples/measurement_demo.py                     # writes the PNG to a temp dir
    python examples/measurement_demo.py --out results --show
"""

import argparse
import math
import tempfile
from pathlib import Path

import cv2
import numpy as np

from visionqc import detection as det
from visionqc import measurement as ms
from visionqc import synthetic as syn
from visionqc.acquisition import show

SIZE = (360, 640)


def ellipse_perimeter(a: float, b: float) -> float:
    """Ramanujan's approximation (relative error < 1e-5 for these axes)."""
    return math.pi * (3 * (a + b) - math.sqrt((3 * a + b) * (a + 3 * b)))


def shapes() -> list[dict]:
    """Known shapes: name, mask and true geometry (None where undefined)."""
    out = []

    def rect(name, c, length, width, angle):
        out.append(dict(
            name=name, kind="square" if length == width else "rectangle",
            mask=syn.polygon_mask(SIZE, syn.rectangle_points(c, length, width, angle)),
            area=length * width, perimeter=2 * (length + width), length=length, width=width,
            angle=None if length == width else angle % 180, center=c,
        ))  # fmt: skip

    def ellipse(name, c, a, b, angle):
        circle = a == b
        mask = (
            syn.disc_mask(SIZE, c, a)
            if circle
            else syn.polygon_mask(SIZE, syn.ellipse_points(c, a, b, angle))
        )
        out.append(dict(
            name=name, kind="circle" if circle else "ellipse", mask=mask, area=math.pi * a * b,
            perimeter=ellipse_perimeter(a, b), length=2 * a, width=2 * b,
            angle=None if circle else angle % 180, center=c,
        ))  # fmt: skip

    rect("rect 140x50 @0", (110.3, 80.4), 140, 50, 0)
    rect("rect 140x50 @33", (330.2, 90.6), 140, 50, 33)
    rect("square 70 @20", (540.7, 85.1), 70, 70, 20)
    ellipse("disc r45", (100.4, 255.3), 45, 45, 0)
    ellipse("ellipse 70x30 @125", (290.6, 260.2), 70, 30, 125)
    tri = np.array([(470.3, 200.8), (420.3, 310.8), (590.3, 300.8)])
    sides = np.linalg.norm(tri - np.roll(tri, 1, axis=0), axis=1)
    x, y = tri[:, 0], tri[:, 1]
    out.append(dict(
        name="triangle", kind="triangle", mask=syn.polygon_mask(SIZE, tri),
        area=0.5 * abs(np.dot(x, np.roll(y, 1)) - np.dot(y, np.roll(x, 1))),
        perimeter=float(sides.sum()), length=None, width=None, angle=None,
        center=tuple(tri.mean(axis=0)),
    ))  # fmt: skip
    return out


def pct(measured: float, true: float | None) -> str:
    return "     -" if true is None else f"{(measured / true - 1) * 100:+6.2f}"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", type=Path, help="output folder (default: temp dir)")
    parser.add_argument("--show", action="store_true", help="display the annotated image")
    args = parser.parse_args()

    known = shapes()
    mask = np.zeros(SIZE, np.uint8)
    for s in known:
        mask |= s["mask"]
    objects = det.find_objects(mask)
    results = ms.measure(mask, objects)
    if len(results) != len(known):
        raise SystemExit(f"Expected {len(known)} objects, found {len(results)}")

    # Match each known shape to the measured object whose centre is nearest.
    matched = []
    for s in known:
        i = min(range(len(results)), key=lambda k: math.dist(results[k].center, s["center"]))
        matched.append((s, results[i]))

    print("Errors vs analytic values (%: relative; px/deg: absolute). '-' = undefined.\n")
    print(f"{'shape':20s} {'area%':>6s} {'perim%':>6s} {'len px':>6s} {'wid px':>6s} "
          f"{'ang deg':>7s} {'ctr px':>6s}  class")  # fmt: skip
    for s, m in matched:
        dl = "     -" if s["length"] is None else f"{m.length - s['length']:+6.2f}"
        dw = "     -" if s["width"] is None else f"{m.width - s['width']:+6.2f}"
        if s["angle"] is None:
            da = "      -"
        else:
            da = f"{(m.angle - s['angle'] + 90) % 180 - 90:+7.2f}"
        dc = math.dist(m.center, s["center"])
        label = ms.classify_shape(m)
        ok = "ok" if label == s["kind"] else f"WRONG (expected {s['kind']})"
        print(f"{s['name']:20s} {pct(m.area, s['area'])} {pct(m.perimeter, s['perimeter'])} "
              f"{dl} {dw} {da} {dc:6.3f}  {label} {ok}")  # fmt: skip

    (s0, m0), (s1, m1) = matched[0], matched[1]
    true_d = math.dist(s0["center"], s1["center"])
    print(f"\nDistance {s0['name']} <-> {s1['name']}: measured {ms.distance(m0, m1):.3f} px, "
          f"true {true_d:.3f} px")  # fmt: skip

    print("\nDisc error vs radius (area %, perimeter %, circularity):")
    for r in (5, 10, 20, 40, 80):
        dm = syn.disc_mask((200, 200), (100.3, 99.6), r)
        (dmeas,) = ms.measure(dm, det.find_objects(dm))
        print(f"  r={r:3d}  {pct(dmeas.area, math.pi * r * r)}  "
              f"{pct(dmeas.perimeter, 2 * math.pi * r)}  {dmeas.circularity:.3f}")  # fmt: skip

    labels = [ms.classify_shape(m) for m in results]
    image = ms.annotate_measurements(mask // 3, results, labels)
    with tempfile.TemporaryDirectory() as tmp:
        out = args.out or Path(tmp)
        out.mkdir(parents=True, exist_ok=True)
        cv2.imwrite(str(out / "measurement.png"), image)
        print(
            f"\nSaved {out / 'measurement.png'}" + ("" if args.out else " (temp, deleted on exit)")
        )
        if args.show:
            show(image, "measurement")


if __name__ == "__main__":
    main()
