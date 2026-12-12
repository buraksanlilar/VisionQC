from pathlib import Path

import cv2
import numpy as np
import pytest

from visionqc import detection as det
from visionqc import preprocessing as pp


def _random_scene(seed: int) -> tuple[np.ndarray, int, int]:
    """Non-touching random shapes in a 4x5 grid; returns (mask, object count, hole count)."""
    rng = np.random.default_rng(seed)
    mask = np.zeros((240, 300), np.uint8)
    count = holes = 0
    for r in range(4):
        for c in range(5):
            if rng.random() < 0.3:
                continue
            cx, cy, size = c * 60 + 30, r * 60 + 30, int(rng.integers(10, 22))
            kind = rng.integers(4)
            if kind == 0:
                cv2.circle(mask, (cx, cy), size, 255, -1)
            elif kind == 1:
                cv2.rectangle(
                    mask, (cx - size, cy - size // 2), (cx + size, cy + size // 2), 255, -1
                )
            elif kind == 2:
                box = cv2.boxPoints(((cx, cy), (2 * size, size), float(rng.integers(10, 80))))
                cv2.fillPoly(mask, [box.round().astype(np.int32)], 255)
            else:
                cv2.circle(mask, (cx, cy), size, 255, -1)
                cv2.circle(mask, (cx, cy), size // 2, 0, -1)
                holes += 1
            count += 1
    return mask, count, holes


# --- counting ---------------------------------------------------------------------------


@pytest.mark.parametrize("seed", range(10))
def test_counts_match_known_scenes(seed):
    mask, count, holes = _random_scene(seed)
    objects = det.find_objects(mask)
    assert len(objects) == count
    assert sum(o.holes for o in objects) == holes
    assert det.count_components(mask) == count  # both methods agree on separated objects


def test_empty_mask_has_no_objects():
    mask = np.zeros((20, 20), np.uint8)
    assert det.find_objects(mask) == []
    assert det.count_components(mask) == 0


def test_object_in_hole_is_separate_and_touching_objects_merge():
    mask = np.zeros((100, 200), np.uint8)
    cv2.circle(mask, (50, 50), 40, 255, -1)
    cv2.circle(mask, (50, 50), 25, 0, -1)
    cv2.circle(mask, (50, 50), 10, 255, -1)  # island inside the hole
    cv2.circle(mask, (130, 50), 20, 255, -1)
    cv2.circle(mask, (165, 50), 20, 255, -1)  # overlaps the previous disc
    objects = det.find_objects(mask)
    assert len(objects) == 3  # ring, island, merged pair
    assert sorted(o.holes for o in objects) == [0, 0, 1]


def test_connectivity_4_vs_8():
    mask = np.zeros((5, 5), np.uint8)
    mask[1, 1] = mask[2, 2] = 255  # diagonal neighbours
    assert det.count_components(mask, connectivity=8) == 1
    assert det.count_components(mask, connectivity=4) == 2


# --- geometry of a single object --------------------------------------------------------


def test_rectangle_box_centroid_area():
    mask = np.zeros((60, 80), np.uint8)
    mask[10:40, 20:40] = 255  # 20 wide, 30 high
    (obj,) = det.find_objects(mask)
    assert obj.bbox == (20, 10, 20, 30)
    assert obj.centroid == pytest.approx((29.5, 24.5))
    assert obj.area == 19 * 29  # polygon through boundary pixel centres
    assert obj.holes == 0
    (cx, cy), (w, h), _ = obj.rotated_box
    assert (cx, cy) == pytest.approx((29.5, 24.5))
    assert sorted((w, h)) == pytest.approx([19, 29])


def test_rotated_rectangle_box():
    mask = np.zeros((200, 200), np.uint8)
    box = cv2.boxPoints(((100, 100), (80, 30), 30.0))
    cv2.fillPoly(mask, [box.round().astype(np.int32)], 255)
    (obj,) = det.find_objects(mask)
    (cx, cy), (w, h), angle = obj.rotated_box
    assert (cx, cy) == pytest.approx((100, 100), abs=1)
    assert sorted((w, h)) == pytest.approx([30, 80], abs=2)
    # OpenCV reports the angle of one side; the long side is at 30 deg either way.
    long_side_angle = angle if w >= h else angle - 90
    assert long_side_angle % 180 == pytest.approx(30, abs=2)
    x, y, bw, bh = obj.bbox
    assert bw > 80 and bh > 30  # axis-aligned box encloses the rotated one


def test_single_pixel_object_uses_point_centroid():
    mask = np.zeros((10, 10), np.uint8)
    mask[3, 7] = 255
    (obj,) = det.find_objects(mask)
    assert obj.area == 0 and obj.centroid == (7.0, 3.0)


def test_objects_sorted_top_to_bottom_left_to_right():
    mask = np.zeros((60, 60), np.uint8)
    mask[40:50, 5:15] = 255
    mask[5:15, 40:50] = 255
    mask[5:15, 5:15] = 255
    assert [o.bbox[:2] for o in det.find_objects(mask)] == [(5, 5), (40, 5), (5, 40)]


# --- filtering --------------------------------------------------------------------------


def test_area_filters():
    mask = np.zeros((60, 100), np.uint8)
    mask[5:7, 5:7] = 255  # speck, contour area 1
    mask[20:30, 20:30] = 255  # area 81
    mask[10:50, 50:90] = 255  # area 1521
    assert len(det.find_objects(mask, min_area=5)) == 2
    assert len(det.find_objects(mask, min_area=5, max_area=100)) == 1
    with pytest.raises(ValueError, match="max_area"):
        det.find_objects(mask, min_area=10, max_area=5)
    with pytest.raises(ValueError, match="min_area"):
        det.find_objects(mask, min_area=-1)


def test_remove_small_keeps_large_regions_unchanged():
    mask, count, _ = _random_scene(3)
    noisy = mask.copy()
    rng = np.random.default_rng(0)
    ys, xs = rng.integers(0, mask.shape[0], 40), rng.integers(0, mask.shape[1], 40)
    noisy[ys, xs] = 255  # specks (some land on objects, which is harmless)
    assert det.count_components(noisy) > count
    cleaned = det.remove_small(noisy, min_area=20)
    assert det.count_components(cleaned) == count
    assert det.count_components(noisy, min_area=20) == count
    # Objects themselves are untouched; only isolated specks go.
    np.testing.assert_array_equal(cleaned[mask > 0], 255)


def test_mask_validation():
    with pytest.raises(ValueError, match="single-channel"):
        det.find_objects(np.zeros((5, 5, 3), np.uint8))
    with pytest.raises(ValueError, match="connectivity"):
        det.count_components(np.zeros((5, 5), np.uint8), connectivity=6)
    with pytest.raises(ValueError, match="connectivity"):
        det.remove_small(np.zeros((5, 5), np.uint8), connectivity=2)


# --- edges ------------------------------------------------------------------------------


def _step() -> np.ndarray:
    img = np.full((40, 40), 50, np.uint8)
    img[:, 20:] = 200  # vertical edge between columns 19 and 20
    return img


def test_sobel_responds_only_at_edge():
    mag = det.sobel(_step())
    assert mag.dtype == np.uint8
    assert np.all(mag[:, :18] == 0) and np.all(mag[:, 22:] == 0)
    assert np.all(mag[5:35, 19:21] == 255)  # 150 * 4 saturates


def test_canny_marks_the_edge():
    edges = det.canny(_step())
    cols = np.unique(np.nonzero(edges)[1])
    assert set(cols) <= {19, 20} and len(cols) >= 1
    assert det.canny(np.full((20, 20), 90, np.uint8)).max() == 0  # flat image: no edges


@pytest.mark.parametrize(
    "kwargs, match",
    [
        ({"low": 200, "high": 100}, "low must not"),
        ({"aperture": 4}, "aperture"),
        ({"low": -1}, "low"),
    ],
)
def test_canny_validation(kwargs, match):
    with pytest.raises(ValueError, match=match):
        det.canny(_step(), **kwargs)


def test_sobel_validation():
    with pytest.raises(ValueError, match="ksize"):
        det.sobel(_step(), ksize=4)


# --- annotation and pipeline ------------------------------------------------------------


def test_annotate_draws_on_copy():
    mask, count, _ = _random_scene(1)
    img = (mask // 2).astype(np.uint8)
    before = img.copy()
    out = det.annotate(img, det.find_objects(mask))
    assert out.shape == (*img.shape, 3)
    np.testing.assert_array_equal(img, before)
    assert np.any(out[:, :, 2] > out[:, :, 0])  # red markers drawn


def test_example_pipeline_counts_noisy_scene():
    mask, count, holes = _random_scene(5)
    rng = np.random.default_rng(1)
    img = np.where(mask > 0, 190, 40).astype(np.float64) + rng.normal(0, 8, mask.shape)
    specks = rng.random(mask.shape)
    img[specks < 0.002], img[specks > 0.998] = 0, 255
    img = np.clip(img, 0, 255).astype(np.uint8)
    steps = pp.load_pipeline(Path(__file__).parents[1] / "examples" / "detection.json")
    objects = det.find_objects(pp.apply_pipeline(img, steps, det.OPERATIONS))
    assert len(objects) == count
    assert sum(o.holes for o in objects) == holes
