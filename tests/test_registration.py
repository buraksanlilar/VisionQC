import cv2
import numpy as np
import pytest

from visionqc import registration as rg
from visionqc import synthetic as syn

SIZE = (240, 320)


@pytest.fixture(scope="module")
def reference():
    rng = np.random.default_rng(5)
    return syn.render_board(syn.random_board(SIZE, rng, components=4), SIZE)


def _transform(angle=10.0, scale=1.05, shift=(8.0, -5.0), persp=(2e-4, -1e-4)):
    h, w = SIZE
    a = np.deg2rad(angle)
    to_origin = np.array([[1, 0, -w / 2], [0, 1, -h / 2], [0, 0, 1]])
    rot = np.diag([scale, scale, 1.0])
    rot[:2, :2] = scale * np.array([[np.cos(a), -np.sin(a)], [np.sin(a), np.cos(a)]])
    back = np.array([[1, 0, w / 2 + shift[0]], [0, 1, h / 2 + shift[1]], [0, 0, 1]])
    p = np.eye(3)
    p[2, :2] = persp
    return back @ p @ rot @ to_origin  # reference -> image


def _moved(reference, h_true, gain=0.8, noise=3.0, seed=0):
    img = cv2.warpPerspective(reference, h_true, SIZE[::-1], flags=cv2.INTER_LINEAR)
    rng = np.random.default_rng(seed)
    return np.clip(img * gain + rng.normal(0, noise, img.shape), 0, 255).astype(np.uint8)


@pytest.mark.parametrize("method, tolerance", [("orb", 3.0), ("sift", 1.0)])
def test_align_recovers_transform(reference, method, tolerance):
    h_true = _transform()
    result = rg.align(_moved(reference, h_true), reference, method)
    assert rg.corner_error(result.homography, np.linalg.inv(h_true), SIZE) < tolerance
    assert result.inliers >= 10 and result.inliers <= result.matches
    assert result.aligned.shape == reference.shape


def test_aligned_image_matches_reference(reference):
    result = rg.align(_moved(reference, _transform(), noise=0), reference, "sift")
    valid = cv2.warpPerspective(
        np.full(SIZE, 255, np.uint8), result.homography, SIZE[::-1], flags=cv2.INTER_NEAREST
    )
    inner = cv2.erode(valid, np.ones((5, 5), np.uint8)) > 0
    diff = np.abs(result.aligned.astype(int) - (reference * 0.8).astype(int))[inner]
    assert np.median(diff) <= 2


def test_ratio_test_rejects_ambiguous_matches():
    _, d = rg.detect_features(np.zeros((10, 10), np.uint8))
    assert d is None and rg.match_features(d, d) == []
    rng = np.random.default_rng(0)
    a = rng.integers(0, 256, (50, 32), dtype=np.uint8)
    # Every descriptor in b appears twice: best and second-best distances tie -> rejected.
    b = np.vstack([a, a])
    assert rg.match_features(a, b, "orb", ratio=0.75) == []
    assert len(rg.match_features(a, a, "orb", ratio=0.75)) == len(a)  # unique: all kept


def test_identity_alignment(reference):
    result = rg.align(reference, reference, "orb")
    assert rg.corner_error(result.homography, np.eye(3), SIZE) < 0.5


def test_align_fails_on_unrelated_image(reference):
    blank = np.full(SIZE, 120, np.uint8)
    with pytest.raises(ValueError):
        rg.align(blank, reference)


def test_corner_error_known_shift():
    shift = np.array([[1, 0, 3], [0, 1, 4], [0, 0, 1]], np.float64)
    assert rg.corner_error(shift, np.eye(3), SIZE) == pytest.approx(5.0)


@pytest.mark.parametrize(
    "call",
    [
        lambda: rg.detect_features(np.zeros((10, 10), np.uint8), "surf"),
        lambda: rg.detect_features(np.zeros((10, 10), np.uint8), "orb", 0),
        lambda: rg.match_features(None, None, ratio=0),
        lambda: rg.estimate_homography((), (), []),
        lambda: rg.estimate_homography((), (), [], ransac_threshold=0),
    ],
)
def test_validation(call):
    with pytest.raises(ValueError):
        call()
