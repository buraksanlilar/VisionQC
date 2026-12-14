"""Phase 08 demo: register transformed boards to their reference with ORB and SIFT.

Each trial renders a synthetic PCB-like board (``synthetic.random_board``), warps it with a
random known homography (rotation, scale, perspective, shift), changes gain and adds noise,
then registers it back. The alignment error is the mean distance of the image corners mapped
by the estimated vs the true homography.

Usage:
    python examples/registration_demo.py                     # writes the PNG to a temp dir
    python examples/registration_demo.py --out results --show
"""

import argparse
import tempfile
import time
from pathlib import Path

import cv2
import numpy as np

from visionqc import registration as rg
from visionqc import synthetic as syn
from visionqc.acquisition import show
from visionqc.preprocessing import side_by_side

SIZE = (480, 640)
SEED = 8
TRIALS = 30
SUCCESS_PX = 2.0  # corner error below which a registration counts as accurate
GROSS_PX = 10.0  # above this (or no homography) it counts as failed; in between: coarse
METHODS = ("orb", "sift")


def homography(angle=0.0, scale=1.0, persp=(0.0, 0.0), shift=(0.0, 0.0)) -> np.ndarray:
    """Reference -> image transform about the image centre."""
    h, w = SIZE
    a = np.deg2rad(angle)
    to_origin = np.array([[1, 0, -w / 2], [0, 1, -h / 2], [0, 0, 1]], np.float64)
    rs = np.eye(3)
    rs[:2, :2] = scale * np.array([[np.cos(a), np.sin(a)], [-np.sin(a), np.cos(a)]])  # CCW
    p = np.eye(3)
    p[2, :2] = persp
    back = np.array([[1, 0, w / 2 + shift[0]], [0, 1, h / 2 + shift[1]], [0, 0, 1]], np.float64)
    return back @ p @ rs @ to_origin


def moved(reference, h_true, gain, noise, rng) -> np.ndarray:
    img = cv2.warpPerspective(reference, h_true, SIZE[::-1], flags=cv2.INTER_LINEAR)
    img = cv2.GaussianBlur(img.astype(np.float32), (0, 0), 0.6) * gain
    return np.clip(np.rint(img + rng.normal(0, noise, img.shape)), 0, 255).astype(np.uint8)


def random_case(rng):
    h = homography(
        rng.uniform(-30, 30), rng.uniform(0.8, 1.25), rng.uniform(-3e-4, 3e-4, 2),
        rng.uniform(-40, 40, 2),
    )  # fmt: skip
    return h, rng.uniform(0.7, 1.2)


def run(image, reference, h_true, method, **kw):
    """Corner error (inf on failure), result and time in ms."""
    t0 = time.perf_counter()
    try:
        r = rg.align(image, reference, method, **kw)
    except ValueError:
        return float("inf"), None, (time.perf_counter() - t0) * 1000
    ms = (time.perf_counter() - t0) * 1000
    return rg.corner_error(r.homography, np.linalg.inv(h_true), SIZE), r, ms


def counts(errors) -> str:
    """accurate/coarse/failed counts."""
    e = np.asarray(errors)
    n_ok, n_fail = int((e < SUCCESS_PX).sum()), int((e >= GROSS_PX).sum())
    return f"{n_ok}/{len(e) - n_ok - n_fail}/{n_fail}"


def summary(errors) -> str:
    """Counts, then median / p95 / max corner error of all non-failed registrations."""
    e = np.asarray(errors)
    ok = e[e < GROSS_PX]
    if len(ok) == 0:
        return f"{counts(e):>8s}"
    return (f"{counts(e):>8s}  median {np.median(ok):.3f}  p95 "
            f"{np.percentile(ok, 95):.3f}  max {ok.max():.3f}")  # fmt: skip


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", type=Path, help="output folder (default: temp dir)")
    parser.add_argument("--show", action="store_true", help="display the result image")
    args = parser.parse_args()

    rng = np.random.default_rng(SEED)
    boards = [syn.render_board(syn.random_board(SIZE, rng), SIZE) for _ in range(TRIALS)]
    cases = [random_case(rng) for _ in range(TRIALS)]
    images = [moved(b, h, g, 3.0, rng) for b, (h, g) in zip(boards, cases, strict=True)]
    print(f"{TRIALS} boards {SIZE[1]}x{SIZE[0]}; random rotation +-30 deg, scale 0.8-1.25, "
          f"perspective +-3e-4, shift +-40 px, gain 0.7-1.2, blur 0.6 px, noise 3 DN "
          f"(seed {SEED}).\nCounts are accurate/coarse/failed: corner error < {SUCCESS_PX} px / "
          f"< {GROSS_PX} px / larger or no homography. Errors: all non-failed runs.\n")  # fmt: skip

    print("1. ORB vs SIFT (defaults: 2000 features, ratio 0.75, RANSAC 3 px):")
    print(
        "  method    counts  corner error px                      keypoints  matches  "
        "inliers  time ms"
    )
    for method in METHODS:
        errs, kps, matches, inl, times = [], [], [], [], []
        for b, img, (h, _) in zip(boards, images, cases, strict=True):
            e, r, ms = run(img, b, h, method)
            errs.append(e)
            times.append(ms)
            if r is not None:
                kps.append(np.mean(r.keypoints))
                matches.append(r.matches)
                inl.append(r.inliers)
        print(f"  {method:6s}  {summary(errs):45s} {np.mean(kps):8.0f} {np.mean(matches):8.0f} "
              f"{np.mean(inl):8.0f} {np.mean(times):8.1f}")  # fmt: skip

    def sweep(title, values, make, label):
        print(f"\n{title}")
        print("  " + f"{label:>8s}  " + "  ".join(f"{m:>28s}" for m in METHODS))
        for v in values:
            row = []
            for method in METHODS:
                errs = []
                for i in range(8):
                    h = make(v)
                    errs.append(run(moved(boards[i], h, 1.0, 3.0, rng), boards[i], h, method)[0])
                e = np.asarray(errs)
                ok = e[e < GROSS_PX]
                med = f"median {np.median(ok):.3f}" if len(ok) else "median    -"
                row.append(f"{counts(e)} {med:>20s}")
            print(f"  {v:>8}  " + "  ".join(f"{r:>28s}" for r in row))

    sweep("2. Rotation (deg), scale 1, 8 boards:", (0, 45, 90, 135, 180),
          lambda a: homography(angle=a), "angle")  # fmt: skip
    sweep("3. Scale, no rotation, 8 boards:", (0.5, 0.67, 0.8, 1.25, 1.5, 2.0),
          lambda s: homography(scale=s), "scale")  # fmt: skip

    print("\n4. Ratio test threshold (first 10 trials):")
    head = ": counts, inlier share, median px"
    print("  ratio  " + "  ".join(f"{m + head:>44s}" for m in METHODS))
    for ratio in (0.6, 0.7, 0.75, 0.8, 0.9, 1.0):
        row = []
        for method in METHODS:
            errs, share = [], []
            for b, img, (h, _) in list(zip(boards, images, cases, strict=True))[:10]:
                e, r, _ = run(img, b, h, method, ratio=ratio)
                errs.append(e)
                if r is not None:
                    share.append(r.inliers / r.matches)
            e = np.asarray(errs)
            ok = e[e < GROSS_PX]
            med = f"{np.median(ok):.3f}" if len(ok) else "-"
            row.append(f"{counts(e)}, {np.mean(share) if share else 0:.2f}, {med}")
        print(f"  {ratio:5.2f}  " + "  ".join(f"{r:>44s}" for r in row))

    print("\n5. Noise sigma (first 10 trials, same transforms):")
    print("  sigma  " + "  ".join(f"{m:>46s}" for m in METHODS))
    for sigma in (0, 5, 10, 20):
        row = []
        for method in METHODS:
            errs = []
            for b, (h, g) in list(zip(boards, cases, strict=True))[:10]:
                errs.append(run(moved(b, h, g, sigma, rng), b, h, method)[0])
            row.append(summary(errs))
        print(f"  {sigma:5d}  " + "  ".join(f"{r:>46s}" for r in row))

    reference, image = boards[0], images[0]
    r = rg.align(image, reference, "sift")
    diff = cv2.absdiff(r.aligned, reference)
    panel = side_by_side(
        [reference, image, r.aligned, diff],
        ["reference", "transformed", "aligned (SIFT)", "abs difference"],
        height=300,
    )
    with tempfile.TemporaryDirectory() as tmp:
        out = args.out or Path(tmp)
        out.mkdir(parents=True, exist_ok=True)
        cv2.imwrite(str(out / "registration.png"), panel)
        note = "" if args.out else " (temp, deleted on exit)"
        print(f"\nSaved {out / 'registration.png'}{note}")
        if args.show:
            show(panel, "registration")


if __name__ == "__main__":
    main()
