"""Phase 07 demo: detect a known component by template matching and measure its sensitivity.

Synthetic boards contain several copies of an IC-like component (``synthetic.draw_component``)
plus distractors (pin-less dark blocks, pads, discs, traces), an illumination gradient, blur
and noise. Positions are known, so the demo reports precision/recall per threshold, location
error, and how the peak score falls with rotation, scale, lighting and noise.

Usage:
    python examples/template_matching_demo.py                     # writes the PNG to a temp dir
    python examples/template_matching_demo.py --out results --show
"""

import argparse
import math
import tempfile
import time
from pathlib import Path

import cv2
import numpy as np

from visionqc import matching as mt
from visionqc import synthetic as syn
from visionqc.acquisition import show

SIZE = (360, 480)
BG = 140
TPL_SIZE = (48, 50)
TPL_CENTER = (25.0, 24.0)
SEED = 7
SCENES = 30
MATCH_RADIUS = 3.0  # px: a detection within this distance of a true centre is correct


def optics(image: np.ndarray, rng: np.random.Generator | None, noise: float) -> np.ndarray:
    out = cv2.GaussianBlur(image.astype(np.float32), (0, 0), 0.7)
    if rng is not None and noise > 0:
        out = out + rng.normal(0, noise, out.shape)
    return np.clip(np.rint(out), 0, 255).astype(np.uint8)


def template() -> np.ndarray:
    return optics(syn.draw_component(np.full(TPL_SIZE, BG, np.uint8), TPL_CENTER), None, 0)


def board(rng: np.random.Generator, count: int = 6) -> tuple[np.ndarray, list]:
    """Synthetic board with ``count`` components and distractors; returns image, centres."""
    img = np.full(SIZE, BG, np.float32)
    h, w = SIZE
    for _ in range(4):  # traces
        y = int(rng.integers(10, h - 10))
        img[y : y + 3, int(rng.integers(0, w // 2)) : int(rng.integers(w // 2, w))] = 180
    centres: list[tuple[float, float]] = []
    blocked: list[tuple[float, float]] = []
    r = syn.component_extent() + 6

    def free_spot() -> tuple[float, float]:
        while True:
            p = (float(rng.uniform(r, w - r)), float(rng.uniform(r, h - r)))
            if all(math.dist(p, q) > 2 * r for q in blocked):
                blocked.append(p)
                return p

    for _ in range(count):
        centres.append(free_spot())
    img = img.astype(np.uint8)
    for _ in range(3):  # distractors: dark pin-less block, bright pad, dark disc
        x, y = free_spot()
        block = syn.polygon_coverage(SIZE, syn.rectangle_points((x, y), 40, 24))
        img = np.rint(img * (1 - block) + 45 * block).astype(np.uint8)
        x, y = free_spot()
        pad = syn.polygon_coverage(SIZE, syn.rectangle_points((x, y), 30, 14))
        img = np.rint(img * (1 - pad) + 215 * pad).astype(np.uint8)
        x, y = free_spot()
        disc = syn.disc_coverage(SIZE, (x, y), 12)
        img = np.rint(img * (1 - disc) + 60 * disc).astype(np.uint8)
    for c in centres:
        img = syn.draw_component(img, c)
    gradient = np.linspace(0.85, 1.15, w, dtype=np.float32)[None, :]  # uneven lighting
    return (img * gradient).clip(0, 255).astype(np.uint8), centres


def evaluate(matches: list[mt.Match], centres: list) -> tuple[int, int, int, list[float]]:
    """Greedy best-score-first assignment within ``MATCH_RADIUS``: TP, FP, FN, errors."""
    free = list(centres)
    errors = []
    for m in matches:
        found = (m.x + TPL_CENTER[0], m.y + TPL_CENTER[1])
        d = [math.dist(found, c) for c in free]
        if d and min(d) <= MATCH_RADIUS:
            errors.append(min(d))
            free.pop(int(np.argmin(d)))
    tp = len(errors)
    return tp, len(matches) - tp, len(free), errors


def peak_near(scores: np.ndarray, centre: tuple[float, float], radius: int = 4) -> float:
    x, y = round(centre[0] - TPL_CENTER[0]), round(centre[1] - TPL_CENTER[1])
    return float(
        scores[max(y - radius, 0) : y + radius + 1, max(x - radius, 0) : x + radius + 1].max()
    )


def single(centre, angle=0.0, scale=1.0, noise=0.0, rng=None) -> np.ndarray:
    img = syn.draw_component(np.full((120, 120), BG, np.uint8), centre, angle, scale)
    return optics(img, rng, noise)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", type=Path, help="output folder (default: temp dir)")
    parser.add_argument("--show", action="store_true", help="display the annotated board")
    args = parser.parse_args()

    rng = np.random.default_rng(SEED)
    tpl = template()
    boards = []
    for _ in range(SCENES):
        img, centres = board(rng)
        boards.append((optics(img, rng, 3.0), centres))
    n_true = sum(len(c) for _, c in boards)
    print(f"{SCENES} boards {SIZE[1]}x{SIZE[0]}, {n_true} components, 9 distractors each, "
          f"gradient 0.85-1.15, blur 0.7 px, noise 3 DN (seed {SEED}); template "
          f"{TPL_SIZE[1]}x{TPL_SIZE[0]} px, ccoeff_normed\n")  # fmt: skip

    print("1. Threshold sweep (all boards):")
    print("  thr    TP   FP   FN  precision  recall  loc err mean/max px")
    times = []
    all_scores = []
    for _, (img, _) in enumerate(boards):
        t0 = time.perf_counter()
        all_scores.append(mt.find_matches(img, tpl, threshold=0.5))
        times.append(time.perf_counter() - t0)
    for thr in (0.80, 0.85, 0.90, 0.95, 0.97):
        tp = fp = fn = 0
        errs: list[float] = []
        for (_, centres), cands in zip(boards, all_scores, strict=True):
            a, b, c, e = evaluate([m for m in cands if m.score >= thr], centres)
            tp, fp, fn = tp + a, fp + b, fn + c
            errs += e
        prec = tp / (tp + fp) if tp + fp else float("nan")
        err = f"{np.mean(errs):.3f}/{np.max(errs):.3f}" if errs else "-"
        print(f"  {thr:.2f}  {tp:4d} {fp:4d} {fn:4d}  {prec:9.3f}  {tp / n_true:6.3f}  {err}")
    true_scores, false_scores = [], []
    for (_, centres), cands in zip(boards, all_scores, strict=True):
        for m in cands:
            found = (m.x + TPL_CENTER[0], m.y + TPL_CENTER[1])
            near = min(math.dist(found, c) for c in centres) <= MATCH_RADIUS
            (true_scores if near else false_scores).append(m.score)
    print(f"  true-match scores: min {min(true_scores):.3f}, median {np.median(true_scores):.3f}; "
          f"best non-component score: {max(false_scores):.3f}")  # fmt: skip
    print(f"  matching time per board (find_matches, threshold 0.5): mean "
          f"{np.mean(times) * 1000:.1f} ms, max {np.max(times) * 1000:.1f} ms")  # fmt: skip

    centre = (60.3, 59.6)
    print("\n2. Rotation sensitivity (peak score near the true position, no noise):")
    line = []
    for angle in (0, 1, 2, 3, 5, 7, 10, 15, 20, 30, 45, 90, 180):
        line.append(
            f"{angle}deg:{peak_near(mt.match_template(single(centre, angle), tpl), centre):.3f}"
        )
    print("  " + "  ".join(line))

    print("\n3. Scale sensitivity:")
    line = []
    for scale in (0.8, 0.9, 0.95, 0.97, 1.0, 1.03, 1.05, 1.1, 1.2):
        s = peak_near(mt.match_template(single(centre, scale=scale), tpl), centre)
        line.append(f"{scale:.2f}:{s:.3f}")
    print("  " + "  ".join(line))

    print("\n4. Lighting (score at the true position, per method):")
    base = single(centre).astype(np.float32)
    ramp = np.linspace(0.6, 1.4, base.shape[1], dtype=np.float32)[None, :]
    cases = {
        "unchanged": base,
        "gain 0.6": base * 0.6,
        "gain 0.6 + offset 40": base * 0.6 + 40,
        "gradient 0.6-1.4": base * ramp,
    }
    print(f"  {'case':22s} {'ccoeff':>7s} {'ccorr':>7s} {'sqdiff':>7s}")
    for name, img in cases.items():
        img8 = np.clip(np.rint(img), 0, 255).astype(np.uint8)
        vals = [peak_near(mt.match_template(img8, tpl, m), centre)
                for m in ("ccoeff_normed", "ccorr_normed", "sqdiff_normed")]  # fmt: skip
        print(f"  {name:22s} " + " ".join(f"{v:7.3f}" for v in vals))
    flat = np.full((120, 120), BG, np.uint8)
    print("  plain background:      " + " ".join(
        f"{mt.match_template(flat + 1, tpl, m).max():7.3f}" if m != "ccoeff_normed" else "      -"
        for m in ("ccoeff_normed", "ccorr_normed", "sqdiff_normed")
    ))  # fmt: skip

    print("\n5. Noise (score at the true position, mean of 10 seeds; location error px):")
    nrng = np.random.default_rng(SEED)
    for sigma in (0, 5, 10, 20, 40):
        sc, err = [], []
        for _ in range(10):
            img = single(centre, noise=sigma, rng=nrng)
            (m,) = mt.find_matches(img, tpl, threshold=-1.0, max_matches=1)
            sc.append(m.score)
            err.append(math.dist((m.x + TPL_CENTER[0], m.y + TPL_CENTER[1]), centre))
        print(f"  sigma {sigma:2d}: score {np.mean(sc):.3f}  error mean {np.mean(err):.3f} "
              f"max {np.max(err):.3f}")  # fmt: skip

    img, _ = boards[0]
    annotated = mt.annotate_matches(img, mt.find_matches(img, tpl, threshold=0.95))
    with tempfile.TemporaryDirectory() as tmp:
        out = args.out or Path(tmp)
        out.mkdir(parents=True, exist_ok=True)
        cv2.imwrite(str(out / "template_matching.png"), annotated)
        note = "" if args.out else " (temp, deleted on exit)"
        print(f"\nSaved {out / 'template_matching.png'}{note}")
        if args.show:
            show(annotated, "template matching")


if __name__ == "__main__":
    main()
