import json

import cv2
import numpy as np
import pytest

from visionqc import golden as gd
from visionqc import synthetic as syn

SIZE = (240, 320)


@pytest.fixture(scope="module")
def board():
    rng = np.random.default_rng(11)
    layout = syn.random_board(SIZE, rng, components=4)
    return layout, syn.render_board(layout, SIZE)


def _capture(image, seed=0, angle=3.0, shift=(6.0, -4.0), gain=0.9, offset=8.0):
    rng = np.random.default_rng(seed)
    h, w = SIZE
    m = cv2.getRotationMatrix2D((w / 2, h / 2), angle, 1.0)
    m[:, 2] += shift
    out = cv2.warpAffine(image, m, (w, h), flags=cv2.INTER_LINEAR, borderValue=120)
    out = cv2.GaussianBlur(out.astype(np.float32), (0, 0), 0.6) * gain + offset
    return np.clip(np.rint(out + rng.normal(0, 3, out.shape)), 0, 255).astype(np.uint8)


def _hit(defects, mask):
    big = cv2.dilate(mask, np.ones((7, 7), np.uint8))
    return any(big[y : y + h, x : x + w].any() for x, y, w, h in (d.bbox for d in defects))


# --- storage and configuration -------------------------------------------------------------


def test_save_load_golden_roundtrip(tmp_path, board):
    _, image = board
    gd.save_golden(tmp_path / "g", image, rois=[(10, 10, 100, 50)])
    loaded, rois = gd.load_golden(tmp_path / "g")
    assert np.array_equal(loaded, image) and rois == ((10, 10, 100, 50),)


def test_load_golden_rejects_bad_metadata(tmp_path, board):
    _, image = board
    gd.save_golden(tmp_path, image)
    bad = '{"size": [5, 5], "channels": 1, "rois": []}'
    (tmp_path / "golden.json").write_text(bad, encoding="utf-8")
    with pytest.raises(ValueError, match="size"):
        gd.load_golden(tmp_path)
    (tmp_path / "golden.json").write_text("{", encoding="utf-8")
    with pytest.raises(ValueError):
        gd.load_golden(tmp_path)


@pytest.mark.parametrize("roi", [(0, 0, 0, 5), (-1, 0, 5, 5), (300, 200, 50, 50), (0, 0, 5.0, 5)])
def test_roi_validation(roi):
    with pytest.raises(ValueError):
        gd.roi_mask(SIZE, [roi])


def test_roi_mask():
    m = gd.roi_mask(SIZE, [(10, 20, 30, 40)])
    assert np.count_nonzero(m) == 1200 and m[20, 10] == 255 and m[60, 10] == 0
    assert np.count_nonzero(gd.roi_mask(SIZE)) == SIZE[0] * SIZE[1]


def test_load_config(tmp_path):
    p = tmp_path / "c.json"
    p.write_text(json.dumps({"method": "absdiff", "threshold": 50, "rois": [[0, 0, 5, 5]]}))
    assert gd.load_config(p) == {"method": "absdiff", "threshold": 50, "rois": [(0, 0, 5, 5)]}
    p.write_text(json.dumps({"treshold": 50}))
    with pytest.raises(ValueError, match="unknown keys"):
        gd.load_config(p)
    p.write_text("[1, 2]")
    with pytest.raises(ValueError):
        gd.load_config(p)


# --- building blocks ------------------------------------------------------------------------


def test_normalize_intensity_recovers_gain_and_offset(board):
    _, image = board
    changed = np.clip(image * 0.7 + 25, 0, 255).astype(np.uint8)
    out = gd.normalize_intensity(changed, image, np.full(SIZE, 255, np.uint8))
    assert np.abs(out.astype(int) - image).mean() < 1.0


def test_ssim_identical_is_one(board):
    _, image = board
    assert np.allclose(gd.ssim_map(image, image), 1.0, atol=1e-4)


def test_tolerance_ignores_subpixel_shift_absdiff_does_not():
    a = syn.polygon_coverage(SIZE, syn.rectangle_points((160.2, 120.3), 80, 40)) * 120 + 60
    b = syn.polygon_coverage(SIZE, syn.rectangle_points((160.7, 120.3), 80, 40)) * 120 + 60
    a, b = a.astype(np.uint8), b.astype(np.uint8)
    assert gd.difference_map(a, b, "tolerance", sigma=0).max() <= 2
    assert gd.difference_map(a, b, "absdiff", sigma=0).max() >= 40


def test_extract_defects_regions():
    diff = np.zeros(SIZE, np.uint8)
    diff[50:60, 100:120] = 90
    diff[200, 10] = 255  # single pixel: below min_area
    (d,) = gd.extract_defects(diff, threshold=40, min_area=12)
    assert d.bbox == (100, 50, 20, 10) and d.area == 200 and d.score == 90
    assert d.centroid == pytest.approx((109.5, 54.5))
    assert gd.extract_defects(diff, threshold=100) == ()


@pytest.mark.parametrize(
    "call",
    [
        lambda: gd.difference_map(np.zeros((5, 5), np.uint8), np.zeros((5, 5), np.uint8), "x"),
        lambda: gd.difference_map(np.zeros((5, 5), np.uint8), np.zeros((6, 5), np.uint8)),
        lambda: gd.difference_map(
            np.zeros((5, 5), np.uint8), np.zeros((5, 5), np.uint8), "ssim", 0
        ),
        lambda: gd.extract_defects(np.zeros((5, 5), np.uint8), threshold=0),
        lambda: gd.inspect(np.zeros((5, 5), np.uint8), np.zeros((6, 6), np.uint8), align=False),
    ],
)
def test_validation(call):
    with pytest.raises(ValueError):
        call()


# --- end-to-end inspection -----------------------------------------------------------------


# Thresholds keep the clean capture defect-free; absdiff then misses the thin scratch.
@pytest.mark.parametrize(
    "method, threshold, found",
    [
        ("tolerance", 25, {"missing", "particle", "scratch"}),
        ("ssim", 110, {"missing", "particle", "scratch"}),
        ("absdiff", 45, {"missing", "particle"}),
    ],
)
def test_inspect_finds_defects_and_passes_clean_board(board, method, threshold, found):
    layout, golden = board
    kinds = ["missing", "particle", "scratch"]
    defective, truth = syn.add_defects(layout, SIZE, kinds, np.random.default_rng(3))
    result = gd.inspect(_capture(defective), golden, method=method, threshold=threshold)
    assert result.inliers is not None and result.inliers >= 10
    assert {kind for kind, mask in truth if _hit(result.defects, mask)} == found
    clean = gd.inspect(_capture(golden, seed=1), golden, method=method, threshold=threshold)
    assert clean.defects == ()


def test_inspect_without_alignment_and_roi(board):
    layout, golden = board
    defective, ((_, mask),) = syn.add_defects(layout, SIZE, ["particle"], np.random.default_rng(4))
    result = gd.inspect(defective, golden, align=False, threshold=25)
    assert result.inliers is None and _hit(result.defects, mask)
    y = int(np.nonzero(mask)[0].mean())  # exclude the particle's rows with the ROI
    roi = (0, 0, SIZE[1], max(y - 20, 1)) if y > 120 else (0, y + 20, SIZE[1], SIZE[0] - y - 20)
    assert not _hit(gd.inspect(defective, golden, rois=[roi], align=False).defects, mask)


def test_annotate_defects(board):
    _, golden = board
    result = gd.inspect(_capture(golden), golden)
    out = gd.annotate_defects(result)
    assert out.shape == (*SIZE, 3) and out.dtype == np.uint8
