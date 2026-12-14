"""Phase 09 demo: golden-sample inspection of synthetic boards with known defects.

For each board a golden sample is rendered and stored (``save_golden``); a defective copy
gets one defect of each kind (missing / rotated / shifted component, particle, scratch,
trace open) with a ground-truth mask, and both a defective and a defect-free copy are
"captured" (small random homography, blur, gain/offset, noise). ``inspect`` aligns each
capture to the golden sample and extracts defect regions.

Reported per method and threshold: detected defects per kind, false regions on defective
boards, and defect-free boards wrongly flagged; then localisation at the configured setting.

Usage:
    python examples/golden_sample_demo.py                          # config: examples/golden.json
    python examples/golden_sample_demo.py --out results --show
"""

import argparse
import tempfile
import time
from pathlib import Path

import cv2
import numpy as np

from visionqc import golden as gd
from visionqc import synthetic as syn
from visionqc.acquisition import show
from visionqc.preprocessing import side_by_side

SIZE = (480, 640)
SEED = 9
BOARDS = 20
KINDS = list(syn.DEFECT_KINDS)
THRESHOLDS = {
    "absdiff": (25, 30, 35, 40, 50, 60),
    "tolerance": (10, 12, 15, 20, 25, 30, 40),
    "ssim": (60, 80, 100, 110, 120, 140),
}
HIT_RADIUS = 3  # px: a region overlapping the truth mask dilated by this counts as a hit


def capture(image: np.ndarray, rng: np.random.Generator) -> np.ndarray:
    """Simulated acquisition: pose change, optics blur, exposure change, sensor noise."""
    h, w = SIZE
    m = cv2.getRotationMatrix2D((w / 2, h / 2), rng.uniform(-6, 6), rng.uniform(0.97, 1.03))
    homography = np.vstack([m, [rng.uniform(-3e-5, 3e-5), rng.uniform(-3e-5, 3e-5), 1]])
    homography[:2, 2] += rng.uniform(-15, 15, 2)
    out = cv2.warpPerspective(image, homography, (w, h), flags=cv2.INTER_LINEAR, borderValue=120)
    out = cv2.GaussianBlur(out.astype(np.float32), (0, 0), 0.6)
    out = out * rng.uniform(0.8, 1.15) + rng.uniform(-10, 10) + rng.normal(0, 3, out.shape)
    return np.clip(np.rint(out), 0, 255).astype(np.uint8)


def hits(defects, mask: np.ndarray) -> list[gd.Defect]:
    """Regions whose box overlaps the (dilated) truth mask."""
    k = 2 * HIT_RADIUS + 1
    big = cv2.dilate(mask, np.ones((k, k), np.uint8))
    return [d for d in defects if big[d.bbox[1] : d.bbox[1] + d.bbox[3],
                                      d.bbox[0] : d.bbox[0] + d.bbox[2]].any()]  # fmt: skip


def box_iou(a, b) -> float:
    ax, ay, aw, ah = a
    bx, by, bw, bh = b
    ix = max(0, min(ax + aw, bx + bw) - max(ax, bx))
    iy = max(0, min(ay + ah, by + bh) - max(ay, by))
    inter = ix * iy
    return inter / (aw * ah + bw * bh - inter)


def union_box(boxes) -> tuple[int, int, int, int]:
    x0 = min(b[0] for b in boxes)
    y0 = min(b[1] for b in boxes)
    x1 = max(b[0] + b[2] for b in boxes)
    y1 = max(b[1] + b[3] for b in boxes)
    return x0, y0, x1 - x0, y1 - y0


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--config", type=Path, default=Path(__file__).with_name("golden.json"))
    parser.add_argument("--out", type=Path, help="output folder (default: temp dir)")
    parser.add_argument("--show", action="store_true", help="display the result image")
    args = parser.parse_args()
    config = gd.load_config(args.config)

    rng = np.random.default_rng(SEED)
    cases = []
    with tempfile.TemporaryDirectory() as store:
        for b in range(BOARDS):
            layout = syn.random_board(SIZE, rng)
            gd.save_golden(Path(store) / f"board{b}", syn.render_board(layout, SIZE))
            golden, _ = gd.load_golden(Path(store) / f"board{b}")  # stored and re-validated
            defective, truth = syn.add_defects(layout, SIZE, KINDS, rng)
            cases.append((golden, capture(defective, rng), capture(golden, rng), truth))
    print(f"{BOARDS} boards {SIZE[1]}x{SIZE[0]}, one defect of each kind per board "
          f"({', '.join(KINDS)}), plus a defect-free capture of each; capture: rotation +-6 deg, "
          f"scale 0.97-1.03, shift +-15 px, perspective, blur 0.6 px, gain 0.8-1.15, "
          f"offset +-10, noise 3 DN (seed {SEED}).\n")  # fmt: skip

    # Difference maps once per method; thresholds are applied afterwards.
    base = {k: v for k, v in config.items() if k not in ("method", "threshold")}
    maps: dict[str, list] = {}
    times: dict[str, list[float]] = {}
    for method in gd.METHODS:
        maps[method], times[method] = [], []
        for golden, bad, good, truth in cases:
            t0 = time.perf_counter()
            r_bad = gd.inspect(bad, golden, method=method, threshold=255, **base)
            times[method].append((time.perf_counter() - t0) * 1000)
            r_good = gd.inspect(good, golden, method=method, threshold=255, **base)
            maps[method].append((r_bad, r_good, truth))

    min_area = config.get("min_area", 12)
    print(
        "1. Threshold sweep (detected per kind of 20; false regions on defective boards; "
        "defect-free boards flagged of 20):"
    )
    print(f"  {'method':9s} {'thr':>3s}  " + " ".join(f"{k[:8]:>8s}" for k in KINDS)
          + "   recall  false-reg  clean-flagged")  # fmt: skip
    for method in gd.METHODS:
        clean_max = [int(rg.difference.max()) for _, rg, _ in maps[method]]
        for thr in THRESHOLDS[method]:
            found = dict.fromkeys(KINDS, 0)
            false_regions = flagged = 0
            for r_bad, r_good, truth in maps[method]:
                defects = gd.extract_defects(r_bad.difference, thr, min_area, r_bad.valid)
                matched = set()
                for kind, mask in truth:
                    h = hits(defects, mask)
                    found[kind] += bool(h)
                    matched |= {id(d) for d in h}
                false_regions += sum(id(d) not in matched for d in defects)
                flagged += bool(gd.extract_defects(r_good.difference, thr, min_area, r_good.valid))
            recall = sum(found.values()) / (BOARDS * len(KINDS))
            print(f"  {method:9s} {thr:3d}  " + " ".join(f"{found[k]:8d}" for k in KINDS)
                  + f"   {recall:6.3f}  {false_regions:9d}  {flagged:13d}")  # fmt: skip
        print(f"  {method:9s} max difference on defect-free captures: min {min(clean_max)}, "
              f"median {int(np.median(clean_max))}, max {max(clean_max)}")  # fmt: skip

    method, thr = config["method"], config["threshold"]
    print(f"\n2. Localisation with the configured setting ({args.config.name}: {config}):")
    print("  kind      detected  regions/defect  box IoU mean  box IoU min  centre err px")
    per_kind: dict[str, list] = {k: [] for k in KINDS}
    for r_bad, _, truth in maps[method]:
        defects = gd.extract_defects(r_bad.difference, thr, min_area, r_bad.valid)
        for kind, mask in truth:
            h = hits(defects, mask)
            if not h:
                continue
            ys, xs = np.nonzero(mask)
            tbox = (int(xs.min()), int(ys.min()), int(np.ptp(xs)) + 1, int(np.ptp(ys)) + 1)
            fbox = union_box([d.bbox for d in h])
            centre = (fbox[0] + fbox[2] / 2, fbox[1] + fbox[3] / 2)
            tcentre = (tbox[0] + tbox[2] / 2, tbox[1] + tbox[3] / 2)
            per_kind[kind].append(
                (len(h), box_iou(fbox, tbox), np.hypot(*np.subtract(centre, tcentre)))
            )
    for kind in KINDS:
        v = np.array(per_kind[kind]) if per_kind[kind] else np.zeros((0, 3))
        if len(v) == 0:
            print(f"  {kind:9s} {0:8d}")
            continue
        print(f"  {kind:9s} {len(v):8d}  {v[:, 0].mean():14.2f}  {v[:, 1].mean():12.3f}  "
              f"{v[:, 1].min():11.3f}  {v[:, 2].mean():13.2f}")  # fmt: skip
    print(f"\n  inspect() time per board (alignment included), {method}: mean "
          f"{np.mean(times[method]):.0f} ms (indicative, one machine)")  # fmt: skip

    golden, bad, _, truth = cases[0]
    result = gd.inspect(bad, golden, **config)
    truth_all = np.maximum.reduce([m for _, m in truth])
    truth_view = cv2.cvtColor(golden, cv2.COLOR_GRAY2BGR)
    truth_view[truth_all > 0] = (0, 0, 255)
    panel = side_by_side(
        [golden, bad, truth_view, gd.annotate_defects(result)],
        ["golden sample", "capture with defects", "truth", f"{method} thr {thr}"],
        height=300,
    )
    with tempfile.TemporaryDirectory() as tmp:
        out = args.out or Path(tmp)
        out.mkdir(parents=True, exist_ok=True)
        cv2.imwrite(str(out / "golden_sample.png"), panel)
        note = "" if args.out else " (temp, deleted on exit)"
        print(f"\nSaved {out / 'golden_sample.png'}{note}")
        if args.show:
            show(panel, "golden sample")


if __name__ == "__main__":
    main()
