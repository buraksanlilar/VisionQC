"""Phase 10 demo: bare-PCB defect detection on DeepPCB template/test pairs.

The dataset is not part of the repository (research use only, see docs/DATASETS.md):
clone it into ``datasets/DeepPCB`` first. Parameters were chosen on the trainval split
(``--sweep``) and are reported on the test split.

Reported: detection and class-aware precision / recall / F1 with the DeepPCB matching rule
(IoU > 0.33), per-class recall, confusion matrix, severity counts, the annotation padding
measured on matched pairs, alignment shifts and time per pair.

Usage:
    python examples/pcb_demo.py                               # test split, examples/pcb.json
    python examples/pcb_demo.py --split trainval --sweep      # parameter sweep (tuning)
    python examples/pcb_demo.py --out results --show          # also save / show a panel
"""

import argparse
import inspect
import itertools
import json
import tempfile
import time
from pathlib import Path

import cv2
import numpy as np

from visionqc import pcb
from visionqc.acquisition import load_image, show
from visionqc.preprocessing import side_by_side

ROOT = Path(__file__).resolve().parents[1] / "datasets" / "DeepPCB" / "PCBData"
SWEEP = {"min_thickness": (3, 4, 5), "min_area": (10, 20, 30), "align": (True, False)}
COLORS = {"critical": (0, 0, 255), "major": (0, 140, 255), "minor": (255, 0, 0)}


def load_config(path: Path) -> dict:
    """``inspect_pair`` keyword arguments from a small JSON object (unknown keys rejected)."""
    if path.stat().st_size > 100_000:
        raise ValueError(f"{path} is too large for a config file")
    config = json.loads(path.read_text(encoding="utf-8"))
    allowed = set(inspect.signature(pcb.inspect_pair).parameters) - {"test", "template"}
    if not isinstance(config, dict) or set(config) - allowed:
        raise ValueError(f"{path}: expected a JSON object with keys from {sorted(allowed)}")
    return config


def annotate(result: pcb.PcbResult, truth: np.ndarray) -> np.ndarray:
    """Aligned test image with truth boxes (green) and detections (severity colour, label)."""
    out = cv2.cvtColor(result.aligned, cv2.COLOR_GRAY2BGR)
    out[result.missing] = (255, 200, 0)
    out[result.extra] = (0, 0, 255)
    for x1, y1, x2, y2, _ in truth:
        cv2.rectangle(out, (int(x1), int(y1)), (int(x2) - 1, int(y2) - 1), (0, 170, 0), 2)
    for d in result.defects:
        x1, y1, x2, y2 = d.box
        cv2.rectangle(out, (x1, y1), (x2 - 1, y2 - 1), COLORS[d.severity], 1)
        cv2.putText(out, d.label, (x1, max(y1 - 3, 10)), cv2.FONT_HERSHEY_SIMPLEX, 0.4,
                    COLORS[d.severity], 1)  # fmt: skip
    return out


def run(data, **kwargs):
    results, shifts, times = [], [], []
    for test, template, truth in data:
        t0 = time.perf_counter()
        r = pcb.inspect_pair(test, template, **kwargs)
        times.append((time.perf_counter() - t0) * 1000)
        results.append((r.defects, truth))
        shifts.append(np.hypot(*r.shift))
    return results, np.array(shifts), np.array(times)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--root", type=Path, default=ROOT, help="DeepPCB PCBData folder")
    parser.add_argument("--split", choices=("test", "trainval"), default="test")
    parser.add_argument("--config", type=Path, default=Path(__file__).with_name("pcb.json"))
    parser.add_argument("--sweep", action="store_true", help="parameter sweep on the split")
    parser.add_argument("--out", type=Path, help="output folder for the panel (default: temp)")
    parser.add_argument("--show", action="store_true", help="display the panel")
    args = parser.parse_args()
    if not (args.root / f"{args.split}.txt").is_file():
        raise SystemExit(f"{args.root / (args.split + '.txt')} not found; see docs/DATASETS.md")
    config = load_config(args.config)

    samples = pcb.load_split(args.root, args.split)
    data = [
        (load_image(s.test, grayscale=True), load_image(s.template, grayscale=True),
         pcb.read_annotations(s.annotation))
        for s in samples
    ]  # fmt: skip
    n_truth = sum(len(t) for *_, t in data)
    print(f"DeepPCB {args.split}: {len(data)} pairs, {n_truth} annotated defects")

    if args.sweep:
        print("\nSweep (other parameters from the config):")
        print("  thick  area  align   det P   det R  det F1   cls P   cls R  cls F1")
        for th, area, al in itertools.product(*SWEEP.values()):
            kw = {**config, "min_thickness": th, "min_area": area, "align": al}
            e = pcb.evaluate(run(data, **kw)[0])
            print(f"  {th:5d}  {area:4d}  {al!s:5s}  " + "  ".join(
                f"{v:6.3f}" for v in (*e["detection"], *e["classified"])))  # fmt: skip
        return

    results, shifts, times = run(data, **config)
    e = pcb.evaluate(results)
    print(f"Config ({args.config.name}): {config}")
    print(f"\nDetections {e['detections']}; IoU > {pcb.IOU_THRESHOLD}")
    print("  detection  (class ignored):  P {:.3f}  R {:.3f}  F1 {:.3f}".format(*e["detection"]))
    print("  classified (class must agree): P {:.3f}  R {:.3f}  F1 {:.3f}".format(
        *e["classified"]))  # fmt: skip
    print("\nRecall per class: " + ", ".join(
        f"{c} {v:.3f}" for c, v in e["recall_per_class"].items()))  # fmt: skip
    print("\nConfusion of matched defects (rows truth, columns predicted):")
    print("  " + " " * 10 + "".join(f"{c[:9]:>10s}" for c in pcb.CLASSES))
    for c, row in zip(pcb.CLASSES, e["confusion"], strict=True):
        print(f"  {c:10s}" + "".join(f"{v:10d}" for v in row))
    diag = np.trace(e["confusion"]) / max(e["confusion"].sum(), 1)
    print(f"  class accuracy on matched defects: {diag:.3f}")

    severities = [d.severity for defects, _ in results for d in defects]
    print("\nSeverity of detections: " + ", ".join(
        f"{s} {severities.count(s)}" for s in ("critical", "major", "minor")))  # fmt: skip

    pad = config.get("pad", 10)
    test_size = data[0][0].shape[0]
    # Region box = detection box shrunk by ``pad``; boxes clipped at the border are skipped.
    gaps = [
        (d.box[0] + pad - t[0], t[2] - d.box[2] + pad, d.box[1] + pad - t[1],
         t[3] - d.box[3] + pad)
        for defects, truth in results
        for ti, di in pcb.match(defects, truth)
        for t, d in [(truth[ti], defects[di])]
        if min(d.box[:2]) > 0 and max(d.box[2:]) < test_size
    ]  # fmt: skip
    print("Annotation padding around matched regions (left, right, top, bottom; median px): "
          f"{np.median(np.array(gaps), axis=0).tolist()}")  # fmt: skip
    print(f"Alignment shift applied: median {np.median(shifts):.2f} px, max {shifts.max():.2f} "
          f"px, pairs shifted {(shifts > 0).sum()} / {len(shifts)}")  # fmt: skip
    print(f"Time per pair: mean {times.mean():.1f} ms, median {np.median(times):.1f} ms "
          f"(indicative, one machine)")  # fmt: skip

    test, template, truth = data[0]
    r = pcb.inspect_pair(test, template, **config)
    panel = side_by_side(
        [template, test, annotate(r, truth)],
        ["template", "test", "green: truth, boxes: detections"],
        height=480,
    )
    with tempfile.TemporaryDirectory() as tmp:
        out = args.out or Path(tmp)
        out.mkdir(parents=True, exist_ok=True)
        cv2.imwrite(str(out / "pcb_inspection.png"), panel)
        note = "" if args.out else " (temp, deleted on exit)"
        print(f"\nSaved {out / 'pcb_inspection.png'} ({samples[0].name}){note}")
        if args.show:
            show(panel, "pcb inspection")


if __name__ == "__main__":
    main()
