"""Bare-PCB defect detection against a defect-free template (DeepPCB-style image pairs).

Pipeline (``inspect_pair``):

1. Copper masks: pixels darker than ``COPPER_LEVEL`` (DeepPCB images are binarised; copper
   is black).
2. Alignment: windowed phase correlation gives a translation; it is kept only when it is
   within ``max_shift`` and reduces the copper XOR, otherwise the pair is used as given.
3. Difference with a +-1 px tolerance band: *extra* copper is test copper outside the
   dilated template copper, *missing* copper is eroded template copper absent from the test.
4. Opening (``open_ksize``), then connected regions per polarity that have at least
   ``min_area`` pixels and contain a ``min_thickness`` square (drops edge slivers).
5. Classification by local topology: the region is pasted into the template and the number
   of copper and background components in a window around it is compared with the
   template. Missing copper that splits a conductor is an *open*, one that adds an enclosed
   hole is a *pin-hole*, otherwise a *mousebite*; extra copper that joins conductors is a
   *short*, one that forms a new island is *spurious copper*, otherwise a *spur*.
6. Box: the region's bounding box grown by ``pad`` pixels, the annotation convention of
   DeepPCB (measured on its trainval split, see ``docs/algorithms/pcb_inspection.md``).
7. Severity from a class table (``SEVERITY``).

``load_split`` and ``read_annotations`` read the DeepPCB file layout; ``evaluate`` repeats the
matching rule of the DeepPCB evaluation script (greedy, IoU > 0.33, class must agree).
"""

import re
from dataclasses import dataclass
from pathlib import Path

import cv2
import numpy as np

from visionqc import preprocessing as pp

# DeepPCB class ids 1..6 (0 = background, unused).
CLASSES = ("open", "short", "mousebite", "spur", "copper", "pin-hole")
# Rule-based severity: opens and shorts break the circuit; the others reduce conductor
# width or clearance. A project convention, not an IPC acceptability class.
SEVERITY = {
    "open": "critical",
    "short": "critical",
    "mousebite": "major",
    "spur": "major",
    "copper": "minor",
    "pin-hole": "minor",
}
COPPER_LEVEL = 128
IOU_THRESHOLD = 0.33  # DeepPCB evaluation script default
_MAX_TEXT_BYTES = 1_000_000
_K3 = np.ones((3, 3), np.uint8)


@dataclass(frozen=True)
class Sample:
    name: str
    test: Path
    template: Path
    annotation: Path


@dataclass(frozen=True)
class PcbDefect:
    box: tuple[int, int, int, int]  # x1, y1, x2, y2 (exclusive), template frame
    label: str  # one of CLASSES
    severity: str
    area: int
    polarity: str  # "missing" or "extra" copper
    reason: str


@dataclass(frozen=True)
class PcbResult:
    defects: tuple[PcbDefect, ...]
    shift: tuple[float, float]  # applied (dx, dy) of the test image; (0, 0) if not aligned
    extra: np.ndarray  # bool masks after opening, template frame
    missing: np.ndarray
    aligned: np.ndarray


# --- dataset files --------------------------------------------------------------------------


def _read_text(path: Path) -> str:
    if path.stat().st_size > _MAX_TEXT_BYTES:
        raise ValueError(f"{path} is larger than {_MAX_TEXT_BYTES} bytes")
    return path.read_text(encoding="utf-8")


def _inside(root: Path, relative: str) -> Path:
    path = (root / relative).resolve()
    if not path.is_relative_to(root):
        raise ValueError(f"path {relative!r} escapes the dataset root")
    return path


def load_split(root: str | Path, split: str = "test") -> list[Sample]:
    """Samples listed in ``<root>/<split>.txt`` (DeepPCB ``PCBData`` folder).

    Each line is ``groupX/X/NNN.jpg groupX/X_not/NNN.txt``; the image pair is
    ``NNN_test.jpg`` / ``NNN_temp.jpg``. Paths are untrusted and must stay inside ``root``.
    """
    if split not in ("test", "trainval"):
        raise ValueError(f"split must be 'test' or 'trainval', got {split!r}")
    root = Path(root).resolve()
    samples = []
    for n, line in enumerate(_read_text(root / f"{split}.txt").splitlines(), 1):
        if not line.strip():
            continue
        parts = line.split()
        if len(parts) != 2 or not parts[0].endswith(".jpg") or not parts[1].endswith(".txt"):
            raise ValueError(f"{split}.txt line {n}: expected '<image>.jpg <annotation>.txt'")
        stem = parts[0][: -len(".jpg")]
        samples.append(
            Sample(
                Path(stem).name,
                _inside(root, stem + "_test.jpg"),
                _inside(root, stem + "_temp.jpg"),
                _inside(root, parts[1]),
            )
        )
    return samples


def read_annotations(path: str | Path, shape: tuple[int, int] = (640, 640)) -> np.ndarray:
    """``(n, 5)`` int array of ``x1, y1, x2, y2, class_id`` (1..6).

    DeepPCB files separate fields with spaces (its README says commas); both are accepted.
    """
    rows = []
    h, w = shape
    for n, line in enumerate(_read_text(Path(path)).splitlines(), 1):
        if not line.strip():
            continue
        fields = re.split(r"[,\s]+", line.strip())
        try:
            x1, y1, x2, y2, c = (int(v) for v in fields)
        except ValueError as exc:
            raise ValueError(f"{path} line {n}: expected 5 integers, got {line!r}") from exc
        if not (0 <= x1 < x2 <= w and 0 <= y1 < y2 <= h and 1 <= c <= len(CLASSES)):
            raise ValueError(f"{path} line {n}: invalid box or class {line!r}")
        rows.append((x1, y1, x2, y2, c))
    return np.array(rows, np.int64).reshape(-1, 5)


# --- inspection -----------------------------------------------------------------------------


def align_translation(
    image: np.ndarray, template: np.ndarray, max_shift: float = 20.0
) -> tuple[np.ndarray, tuple[float, float]]:
    """Shift ``image`` onto ``template`` by windowed phase correlation (gray uint8 in/out).

    The shift is rejected (image returned unchanged, shift (0, 0)) when it is larger than
    ``max_shift`` or does not reduce the number of differing copper pixels: phase
    correlation occasionally locks onto a periodic pattern or the defects.
    """
    img, ref = pp.to_gray(image), pp.to_gray(template)
    if img.shape != ref.shape:
        raise ValueError(f"image {img.shape} and template {ref.shape} differ in size")
    h, w = ref.shape
    window = cv2.createHanningWindow((w, h), cv2.CV_32F)
    (dx, dy), _ = cv2.phaseCorrelate(ref.astype(np.float32), img.astype(np.float32), window)
    if np.hypot(dx, dy) > max_shift:
        return img, (0.0, 0.0)
    m = np.float32([[1, 0, -dx], [0, 1, -dy]])
    shifted = cv2.warpAffine(img, m, (w, h), flags=cv2.INTER_LINEAR, borderValue=255)
    ref_cu = ref < COPPER_LEVEL
    inner = (slice(int(abs(dy)) + 1, h - int(abs(dy)) - 1),
             slice(int(abs(dx)) + 1, w - int(abs(dx)) - 1))  # fmt: skip
    before = np.count_nonzero(((img < COPPER_LEVEL) ^ ref_cu)[inner])
    after = np.count_nonzero(((shifted < COPPER_LEVEL) ^ ref_cu)[inner])
    if after >= before:
        return img, (0.0, 0.0)
    return shifted, (float(dx), float(dy))


def _components(mask: np.ndarray, connectivity: int, min_area: int) -> int:
    """Components of at least ``min_area`` pixels: specks left by binarisation along rough
    defect edges would otherwise count as splits or holes."""
    stats = cv2.connectedComponentsWithStats(mask.astype(np.uint8), connectivity=connectivity)[2]
    return int(np.count_nonzero(stats[1:, cv2.CC_STAT_AREA] >= min_area))


def classify(
    template_cu: np.ndarray, test_cu: np.ndarray, region: np.ndarray, polarity: str,
    window: int = 12, min_part: int = 20,
) -> tuple[str, str]:  # fmt: skip
    """Defect class and reason from the topology change the region alone causes.

    ``region`` is a bool mask of one defect; the test copper inside it (dilated by 1 px,
    the tolerance band) is pasted into the template, and copper / background component
    counts in the region's box grown by ``window`` px are compared with the template.
    """
    ys, xs = np.nonzero(region)
    h, w = region.shape
    y0, y1 = max(ys.min() - window, 0), min(ys.max() + window + 1, h)
    x0, x1 = max(xs.min() - window, 0), min(xs.max() + window + 1, w)
    before = template_cu[y0:y1, x0:x1]
    paste = cv2.dilate(region[y0:y1, x0:x1].astype(np.uint8), _K3).astype(bool)
    after = np.where(paste, test_cu[y0:y1, x0:x1], before)
    d_cu = _components(after, 8, min_part) - _components(before, 8, min_part)
    # Background uses 4-connectivity, the dual of 8-connected copper.
    d_bg = _components(~after, 4, min_part) - _components(~before, 4, min_part)
    counts = f"copper components {d_cu:+d}, background components {d_bg:+d}"
    if polarity == "missing":
        if d_cu > 0:
            return "open", f"missing copper splits a conductor ({counts})"
        if d_bg > 0:
            return "pin-hole", f"missing copper forms an enclosed hole ({counts})"
        return "mousebite", f"missing copper at a conductor edge, no split ({counts})"
    if polarity != "extra":
        raise ValueError(f"polarity must be 'missing' or 'extra', got {polarity!r}")
    if d_cu < 0:
        return "short", f"extra copper joins conductors ({counts})"
    if d_cu > 0:
        return "copper", f"extra copper forms an isolated island ({counts})"
    return "spur", f"extra copper attached to one conductor ({counts})"


def inspect_pair(
    test: np.ndarray,
    template: np.ndarray,
    align: bool = True,
    max_shift: float = 20.0,
    open_ksize: int = 3,
    min_area: int = 10,
    min_thickness: int = 4,
    pad: int = 10,
    margin: int = 4,
    window: int = 12,
) -> PcbResult:
    """Detect, localise and classify defects of ``test`` against ``template``.

    A region is reported when it has at least ``min_area`` pixels and contains a full
    ``min_thickness`` x ``min_thickness`` square. ``margin`` pixels along the border (plus
    the alignment shift) are ignored: the template and test crops do not cover the same
    board area there.
    """
    pp._check_image(test)
    pp._check_image(template)
    for name, v in (("min_area", min_area), ("pad", pad), ("margin", margin),
                    ("window", window)):  # fmt: skip
        if isinstance(v, bool) or not isinstance(v, int) or v < 0:
            raise ValueError(f"{name} must be an integer >= 0, got {v!r}")
    for name, v in (("open_ksize", open_ksize), ("min_thickness", min_thickness)):
        if isinstance(v, bool) or not isinstance(v, int) or v < 1:
            raise ValueError(f"{name} must be an integer >= 1, got {v!r}")
    ref = pp.to_gray(template)
    if align:
        aligned, shift = align_translation(test, ref, max_shift)
    else:
        aligned, shift = pp.to_gray(test), (0.0, 0.0)
        if aligned.shape != ref.shape:
            raise ValueError(f"test {aligned.shape} and template {ref.shape} differ in size")
    tmpl_cu, test_cu = ref < COPPER_LEVEL, aligned < COPPER_LEVEL
    extra = test_cu & ~cv2.dilate(tmpl_cu.astype(np.uint8), _K3).astype(bool)
    missing = cv2.erode(tmpl_cu.astype(np.uint8), _K3).astype(bool) & ~test_cu

    h, w = ref.shape
    bx, by = margin + int(np.ceil(abs(shift[0]))), margin + int(np.ceil(abs(shift[1])))
    valid = np.zeros((h, w), bool)
    valid[by : h - by, bx : w - bx] = True
    kernel = np.ones((open_ksize, open_ksize), np.uint8)
    core_kernel = np.ones((min_thickness, min_thickness), np.uint8)
    defects = []
    masks = {}
    for polarity, diff in (("missing", missing), ("extra", extra)):
        diff = cv2.morphologyEx((diff & valid).astype(np.uint8), cv2.MORPH_OPEN, kernel)
        n, labels, stats, _ = cv2.connectedComponentsWithStats(diff, connectivity=8)
        # Regions that contain a full min_thickness square; thin slivers along conductor
        # edges (local misregistration, line-width change) contain none.
        thick = np.zeros(n, bool)
        thick[np.unique(labels[cv2.erode(diff, core_kernel) > 0])] = True
        keep = (stats[:, cv2.CC_STAT_AREA] >= min_area) & thick
        keep[0] = False
        masks[polarity] = keep[labels]
        for i in np.flatnonzero(keep):
            x, y, rw, rh, area = (int(v) for v in stats[i])
            label, reason = classify(tmpl_cu, test_cu, labels == i, polarity, window)
            box = (max(x - pad, 0), max(y - pad, 0), min(x + rw + pad, w), min(y + rh + pad, h))
            defects.append(PcbDefect(box, label, SEVERITY[label], area, polarity, reason))
    defects.sort(key=lambda d: -d.area)
    return PcbResult(tuple(defects), shift, masks["extra"], masks["missing"], aligned)


# --- evaluation -----------------------------------------------------------------------------


def box_iou(a: tuple[int, ...], b: tuple[int, ...]) -> float:
    """IoU of two ``x1, y1, x2, y2`` boxes."""
    iw = max(0, min(a[2], b[2]) - max(a[0], b[0]))
    ih = max(0, min(a[3], b[3]) - max(a[1], b[1]))
    inter = iw * ih
    union = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - inter
    return inter / union if union > 0 else 0.0


def match(
    defects: tuple[PcbDefect, ...] | list[PcbDefect], truth: np.ndarray,
    iou: float = IOU_THRESHOLD,
) -> list[tuple[int, int]]:  # fmt: skip
    """``(truth_index, defect_index)`` pairs, matched like the DeepPCB script: truth boxes in
    file order, each takes the first unmatched detection with IoU > ``iou`` (class ignored
    here; compare labels for class-aware scores)."""
    used: set[int] = set()
    pairs = []
    for t, row in enumerate(truth):
        for d, defect in enumerate(defects):
            if d not in used and box_iou(tuple(row[:4]), defect.box) > iou:
                used.add(d)
                pairs.append((t, d))
                break
    return pairs


def evaluate(results: list[tuple[tuple[PcbDefect, ...], np.ndarray]]) -> dict:
    """Detection (class-agnostic) and classification-aware precision / recall / F1 over
    ``(defects, truth)`` per image, plus a confusion matrix of matched pairs
    (rows: truth class, columns: predicted class, order of ``CLASSES``)."""
    n_det = n_gt = hits = correct = 0
    confusion = np.zeros((len(CLASSES), len(CLASSES)), np.int64)
    per_class_gt = np.zeros(len(CLASSES), np.int64)
    per_class_hit = np.zeros(len(CLASSES), np.int64)
    for defects, truth in results:
        n_det += len(defects)
        n_gt += len(truth)
        for c in truth[:, 4]:
            per_class_gt[c - 1] += 1
        for t, d in match(defects, truth):
            c = int(truth[t, 4]) - 1
            p = CLASSES.index(defects[d].label)
            hits += 1
            per_class_hit[c] += 1
            confusion[c, p] += 1
            correct += c == p

    def prf(tp: int) -> tuple[float, float, float]:
        p = tp / n_det if n_det else 0.0
        r = tp / n_gt if n_gt else 0.0
        return p, r, (2 * p * r / (p + r) if p + r else 0.0)

    return {
        "images": len(results),
        "truth": n_gt,
        "detections": n_det,
        "detection": prf(hits),
        "classified": prf(correct),
        "recall_per_class": {
            c: float(hit / gt) if gt else 0.0
            for c, hit, gt in zip(CLASSES, per_class_hit, per_class_gt, strict=True)
        },
        "confusion": confusion,
    }
