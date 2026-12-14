import math

import cv2
import numpy as np
import pytest

from visionqc import matching as mt
from visionqc import synthetic as syn

BG = 140
TPL_SIZE = (48, 50)  # h, w
TPL_CENTER = (25.0, 24.0)  # component centre inside the template (x, y)


def _template():
    return cv2.GaussianBlur(
        syn.draw_component(np.full(TPL_SIZE, BG, np.uint8), TPL_CENTER), (0, 0), 0.7
    )


def _scene(centers, size=(200, 300), angle=0.0, noise=3.0, seed=0, distractors=True):
    img = np.full(size, BG, np.uint8)
    if distractors:  # pin-less dark blocks and discs: similar intensity, different pattern
        img[20:44, 250:290] = 45
        img = np.maximum(img, syn.disc_mask(size, (270.2, 160.4), 14) // 255 * 215)
    for c in centers:
        img = syn.draw_component(img, c, angle)
    img = cv2.GaussianBlur(img, (0, 0), 0.7)
    rng = np.random.default_rng(seed)
    return np.clip(img + rng.normal(0, noise, img.shape), 0, 255).astype(np.uint8)


def _found_center(m):
    return m.x + TPL_CENTER[0], m.y + TPL_CENTER[1]


def test_single_match_position_and_score():
    m = mt.find_matches(_scene([(80.0, 90.0)], noise=0), _template(), 0.95)
    assert len(m) == 1  # the pin-less dark block distractor scores ~0.91
    assert m[0].score > 0.999
    assert math.dist(_found_center(m[0]), (80, 90)) < 0.05


@pytest.mark.parametrize("offset", [(0.25, 0.5), (0.5, 0.75), (0.8, 0.1)])
def test_subpixel_refinement(offset):
    c = (80 + offset[0], 90 + offset[1])
    (m,) = mt.find_matches(_scene([c], noise=0), _template(), 0.95)
    assert math.dist(_found_center(m), c) < 0.1


def test_multiple_matches_with_distractors():
    centers = [(40.3, 40.2), (120.6, 45.1), (200.2, 50.7), (60.1, 150.4), (170.8, 140.3)]
    matches = mt.find_matches(_scene(centers), _template(), 0.95)
    assert len(matches) == len(centers)
    for c in centers:
        assert min(math.dist(_found_center(m), c) for m in matches) < 0.2
    # At a low threshold the dark pin-less block is also reported: NCC is dominated by the body.
    assert len(mt.find_matches(_scene(centers), _template(), 0.85)) == len(centers) + 1
    assert [m.score for m in matches] == sorted((m.score for m in matches), reverse=True)


def test_nms_removes_overlaps_and_max_matches():
    scene = _scene([(60.3, 60.2), (150.1, 70.6)])
    matches = mt.find_matches(scene, _template(), threshold=0.0, max_overlap=0.1)
    for i, a in enumerate(matches):
        for b in matches[i + 1 :]:
            assert mt.box_iou(a, b) <= 0.1 + 1e-9
    assert len(mt.find_matches(scene, _template(), 0.0, max_matches=2)) == 2


def test_ccoeff_is_invariant_to_gain_and_offset():
    scene = _scene([(80.0, 90.0)], noise=0, distractors=False).astype(np.float64)
    dim = np.clip(scene * 0.6 + 30, 0, 255).astype(np.uint8)
    tpl = _template()
    (m,) = mt.find_matches(dim, tpl, 0.5, "ccoeff_normed")
    assert m.score > 0.99
    # 1 - normalized SSD drops to ~0.95 (plain background scores ~0.8): not invariant.
    assert mt.match_template(dim, tpl, "sqdiff_normed").max() < 0.97


def test_half_turn_scores_lower_but_still_high():
    # Only the small pin-1 marker differs after a 180 degree turn: the score drops a little,
    # so orientation cannot be checked reliably with a global threshold.
    scene = _scene([(80.0, 90.0)], angle=180, noise=0, distractors=False)
    upright = _scene([(80.0, 90.0)], noise=0, distractors=False)
    tpl = _template()
    turned, ok = mt.match_template(scene, tpl).max(), mt.match_template(upright, tpl).max()
    assert ok > 0.999 and 0.9 < turned < 0.98


def test_sqdiff_scores_are_higher_better():
    s = mt.match_template(_scene([(80.0, 90.0)], noise=0), _template(), "sqdiff_normed")
    y, x = np.unravel_index(np.argmax(s), s.shape)
    assert math.dist((x + TPL_CENTER[0], y + TPL_CENTER[1]), (80, 90)) < 1


def test_negative_threshold_keeps_best():
    (m,) = mt.find_matches(_scene([(80.0, 90.0)]), _template(), threshold=-1.0, max_matches=1)
    assert math.dist(_found_center(m), (80, 90)) < 0.2


def test_no_match_returns_empty():
    noise = np.random.default_rng(1).integers(0, 255, (100, 100), dtype=np.uint8)
    assert mt.find_matches(noise, _template(), 0.9) == []


@pytest.mark.parametrize(
    "call",
    [
        lambda t: mt.match_template(np.zeros((100, 100), np.uint8), t, "bogus"),
        lambda t: mt.match_template(np.zeros((20, 20), np.uint8), t),
        lambda t: mt.match_template(np.zeros((100, 100), np.uint8), np.full((5, 5), 9, np.uint8)),
        lambda t: mt.find_matches(np.zeros((100, 100), np.uint8), t, threshold=2),
        lambda t: mt.find_matches(np.zeros((100, 100), np.uint8), t, max_overlap=-0.1),
        lambda t: mt.find_matches(np.zeros((100, 100), np.uint8), t, max_matches=0),
    ],
)
def test_validation(call):
    with pytest.raises(ValueError):
        call(_template())


def test_annotate_matches():
    scene = _scene([(80.0, 90.0)])
    out = mt.annotate_matches(scene, mt.find_matches(scene, _template(), 0.8))
    assert out.shape == (*scene.shape, 3) and not np.array_equal(out[..., 1], scene)
