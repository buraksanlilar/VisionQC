"""Template matching: score maps, multi-object detection with non-maximum suppression.

Normalized cross-correlation (``cv2.matchTemplate``) finds a reference pattern at a fixed
scale and orientation. Sensitivity to rotation, scale and lighting is measured in
``docs/algorithms/template_matching.md``; there is no rotation or scale search here.

Scores are oriented so that higher is better for every method (``sqdiff_normed`` is returned
as ``1 - sqdiff``). A match position is the template's top-left corner in image pixels,
refined to sub-pixel precision by a parabola through the score peak.
"""

from collections.abc import Sequence
from dataclasses import dataclass

import cv2
import numpy as np

from visionqc import preprocessing as pp

_METHODS = {
    "ccoeff_normed": cv2.TM_CCOEFF_NORMED,
    "ccorr_normed": cv2.TM_CCORR_NORMED,
    "sqdiff_normed": cv2.TM_SQDIFF_NORMED,
}


@dataclass(frozen=True)
class Match:
    """One detection: template top-left ``(x, y)`` (sub-pixel), template size and score."""

    x: float
    y: float
    width: int
    height: int
    score: float

    @property
    def center(self) -> tuple[float, float]:
        """Centre of the matched template window (pixel-centre convention)."""
        return self.x + (self.width - 1) / 2, self.y + (self.height - 1) / 2


def match_template(
    image: np.ndarray, template: np.ndarray, method: str = "ccoeff_normed"
) -> np.ndarray:
    """Score map ``(H - h + 1, W - w + 1)`` float32, higher = better.

    ``ccoeff_normed`` (zero-mean normalized correlation, default) is invariant to linear
    brightness/contrast changes; ``ccorr_normed`` only to gain; ``sqdiff_normed`` to neither.
    Gray and BGR inputs are converted to gray. A constant template has no defined
    ``ccoeff_normed`` score and is rejected.
    """
    if method not in _METHODS:
        raise ValueError(f"Unknown method {method!r}; use {sorted(_METHODS)}")
    img, tpl = pp.to_gray(image), pp.to_gray(template)
    if tpl.shape[0] > img.shape[0] or tpl.shape[1] > img.shape[1]:
        raise ValueError(f"template {tpl.shape} is larger than image {img.shape}")
    if method == "ccoeff_normed" and tpl.min() == tpl.max():
        raise ValueError("template is constant; ccoeff_normed is undefined")
    scores = cv2.matchTemplate(img, tpl, _METHODS[method])
    return 1.0 - scores if method == "sqdiff_normed" else scores


def _refine(scores: np.ndarray, x: int, y: int) -> tuple[float, float]:
    """Sub-pixel peak by fitting a parabola through the 3 neighbours along each axis."""

    def offset(a: float, b: float, c: float) -> float:
        d = a - 2 * b + c
        return 0.0 if d >= 0 else float(np.clip(0.5 * (a - c) / d, -0.5, 0.5))

    h, w = scores.shape
    dx = offset(*scores[y, x - 1 : x + 2]) if 0 < x < w - 1 else 0.0
    dy = offset(*scores[y - 1 : y + 2, x]) if 0 < y < h - 1 else 0.0
    return x + dx, y + dy


def find_matches(
    image: np.ndarray,
    template: np.ndarray,
    threshold: float = 0.8,
    method: str = "ccoeff_normed",
    max_overlap: float = 0.3,
    max_matches: int | None = None,
) -> list[Match]:
    """All occurrences of ``template`` with score >= ``threshold``, best first.

    Candidates are local maxima of the score map (3x3); overlapping candidates are removed by
    non-maximum suppression (``cv2.dnn.NMSBoxes``): a candidate is dropped when its box
    overlaps a better one with IoU > ``max_overlap``.
    """
    if not -1.0 <= threshold <= 1.0:
        raise ValueError(f"threshold must be in [-1, 1], got {threshold!r}")
    if not 0.0 <= max_overlap <= 1.0:
        raise ValueError(f"max_overlap must be in [0, 1], got {max_overlap!r}")
    if max_matches is not None and (isinstance(max_matches, bool) or max_matches < 1):
        raise ValueError(f"max_matches must be >= 1, got {max_matches!r}")
    scores = match_template(image, template, method)
    th, tw = template.shape[:2]
    peaks = (scores >= threshold) & (scores == cv2.dilate(scores, np.ones((3, 3), np.uint8)))
    ys, xs = np.nonzero(peaks)
    if len(xs) == 0:
        return []
    values = scores[ys, xs].astype(float)
    boxes = [(int(x), int(y), tw, th) for x, y in zip(xs, ys, strict=True)]
    # NMSBoxes needs non-negative scores; shift [-1, 1] to [0, 2] (candidates already passed).
    keep = np.asarray(cv2.dnn.NMSBoxes(boxes, (values + 1).tolist(), 0.0, max_overlap), int)
    keep = keep.ravel()
    keep = keep[np.argsort(-values[keep], kind="stable")]
    if max_matches is not None:
        keep = keep[:max_matches]
    matches = []
    for i in keep:
        x, y = _refine(scores, int(xs[i]), int(ys[i]))
        matches.append(Match(x, y, tw, th, float(values[i])))
    return matches


def box_iou(a: Match, b: Match) -> float:
    """Intersection over union of two match windows."""
    ix = max(0.0, min(a.x + a.width, b.x + b.width) - max(a.x, b.x))
    iy = max(0.0, min(a.y + a.height, b.y + b.height) - max(a.y, b.y))
    inter = ix * iy
    return inter / (a.width * a.height + b.width * b.height - inter)


def annotate_matches(image: np.ndarray, matches: Sequence[Match]) -> np.ndarray:
    """BGR copy of ``image`` with match boxes and scores."""
    pp._check_image(image)
    out = cv2.cvtColor(image, cv2.COLOR_GRAY2BGR) if image.ndim == 2 else image.copy()
    for m in matches:
        x, y = round(m.x), round(m.y)
        cv2.rectangle(out, (x, y), (x + m.width - 1, y + m.height - 1), (0, 200, 0), 1)
        cv2.putText(
            out, f"{m.score:.2f}", (x, max(y - 3, 10)), cv2.FONT_HERSHEY_SIMPLEX, 0.35,
            (0, 200, 255), 1,
        )  # fmt: skip
    return out
