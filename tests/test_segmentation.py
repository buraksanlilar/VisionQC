import json

import cv2
import numpy as np
import pytest

from visionqc import preprocessing as pp
from visionqc import segmentation as seg


def _scene(bg: int = 40, fg: int = 200) -> tuple[np.ndarray, np.ndarray]:
    """Gray image with a bright square and disc; returns (image, truth mask)."""
    img = np.full((80, 100), bg, np.uint8)
    truth = np.zeros_like(img)
    for target, value in ((img, fg), (truth, 255)):
        cv2.rectangle(target, (10, 10), (39, 49), value, -1)
        cv2.circle(target, (70, 40), 15, value, -1)
    return img, truth


def _noisy(img: np.ndarray, sigma: float = 10.0, seed: int = 0) -> np.ndarray:
    rng = np.random.default_rng(seed)
    return np.clip(img + rng.normal(0, sigma, img.shape), 0, 255).astype(np.uint8)


def _gradient(img: np.ndarray, lo: float = 0.3, hi: float = 1.3) -> np.ndarray:
    field = np.linspace(lo, hi, img.shape[1])[None, :]
    return np.clip(img * field, 0, 255).astype(np.uint8)


# --- thresholds -------------------------------------------------------------------------


def test_threshold_exact_on_clean_image():
    img, truth = _scene()
    mask = seg.threshold(img, 127)
    assert mask.dtype == np.uint8 and set(np.unique(mask)) <= {0, 255}
    np.testing.assert_array_equal(mask, truth)


def test_threshold_boundary_and_inverse():
    img = np.array([[99, 100, 101]], np.uint8)
    np.testing.assert_array_equal(seg.threshold(img, 100), [[0, 0, 255]])  # strictly greater
    np.testing.assert_array_equal(seg.threshold(img, 100, inverse=True), [[255, 255, 0]])


def test_threshold_accepts_bgr():
    img, truth = _scene()
    bgr = cv2.cvtColor(img, cv2.COLOR_GRAY2BGR)
    np.testing.assert_array_equal(seg.threshold(bgr, 127), truth)


@pytest.mark.parametrize("value", [-1, 256, "100", True, None])
def test_threshold_rejects_bad_value(value):
    with pytest.raises(ValueError, match="value"):
        seg.threshold(_scene()[0], value)


def test_otsu_picks_value_between_modes_and_survives_global_dimming():
    img, truth = _scene()
    noisy = _noisy(img)
    mask, value = seg.otsu_with_value(noisy)
    assert 40 < value < 200
    assert seg.mask_iou(mask, truth) > 0.98
    dim = (noisy * 0.4).astype(np.uint8)
    assert seg.mask_iou(seg.otsu(dim), truth) > 0.95
    assert seg.mask_iou(seg.threshold(dim, 127), truth) == 0.0  # fixed threshold fails


def test_adaptive_handles_gradient_where_global_fails():
    img, truth = _scene()
    lit = _noisy(_gradient(img), sigma=4)
    # Block larger than the objects so their interiors stay foreground.
    mask = seg.closing(seg.adaptive(lit, block_size=71, c=-10), ksize=5)
    assert seg.mask_iou(mask, truth) > 0.85
    assert seg.mask_iou(seg.threshold(lit, 127), truth) < 0.7


def test_adaptive_validation():
    img = _scene()[0]
    with pytest.raises(ValueError, match="Kernel size"):
        seg.adaptive(img, block_size=4)
    with pytest.raises(ValueError, match="method"):
        seg.adaptive(img, method="median")
    with pytest.raises(ValueError, match="c must"):
        seg.adaptive(img, c="5")


# --- HSV --------------------------------------------------------------------------------


def _color_scene() -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    img = np.full((60, 90, 3), (90, 90, 90), np.uint8)
    red, green = np.zeros((60, 90), np.uint8), np.zeros((60, 90), np.uint8)
    cv2.circle(img, (20, 30), 12, (30, 30, 220), -1)
    cv2.circle(red, (20, 30), 12, 255, -1)
    cv2.rectangle(img, (50, 15), (79, 44), (40, 200, 40), -1)
    cv2.rectangle(green, (50, 15), (79, 44), 255, -1)
    return img, red, green


def test_hsv_range_selects_colour_with_hue_wraparound():
    img, red, green = _color_scene()
    np.testing.assert_array_equal(seg.hsv_range(img, [170, 100, 50], [10, 255, 255]), red)
    np.testing.assert_array_equal(seg.hsv_range(img, [45, 100, 50], [75, 255, 255]), green)


def test_hsv_range_robust_to_dimming():
    img, red, _ = _color_scene()
    dim = (img * 0.4).astype(np.uint8)  # V drops, hue and saturation stay
    assert seg.mask_iou(seg.hsv_range(dim, [170, 100, 50], [10, 255, 255]), red) > 0.99


@pytest.mark.parametrize(
    "lower, upper, match",
    [
        ([180, 0, 0], [10, 255, 255], "lower"),
        ([0, 0, 0], [10, 255], "upper"),
        ([0, 200, 0], [10, 100, 255], "S and V"),
        ([0.5, 0, 0], [10, 255, 255], "lower"),
    ],
)
def test_hsv_range_validation(lower, upper, match):
    with pytest.raises(ValueError, match=match):
        seg.hsv_range(_color_scene()[0], lower, upper)


def test_hsv_range_rejects_gray():
    with pytest.raises(ValueError, match="BGR"):
        seg.hsv_range(_scene()[0], [0, 0, 0], [10, 255, 255])


# --- masking and morphology -------------------------------------------------------------


def test_apply_mask():
    img, truth = _scene()
    bgr = cv2.cvtColor(img, cv2.COLOR_GRAY2BGR)
    out = seg.apply_mask(bgr, truth)
    assert np.all(out[truth == 0] == 0) and np.all(out[truth > 0] == 200)
    with pytest.raises(ValueError, match="does not match"):
        seg.apply_mask(bgr, truth[:-1])
    with pytest.raises(ValueError, match="single-channel"):
        seg.apply_mask(bgr, bgr)


def test_opening_removes_specks_closing_fills_holes():
    _, truth = _scene()
    specks = truth.copy()
    specks[[5, 70, 75], [60, 5, 95]] = 255  # isolated foreground pixels
    # Opening also trims thin parts of real objects (square corners with an ellipse kernel,
    # 1-pixel tips of a rasterized disc), so compare with opening the clean mask.
    opened = seg.opening(specks, ksize=3)
    np.testing.assert_array_equal(opened, seg.opening(truth, ksize=3))
    assert seg.mask_iou(opened, truth) > 0.99
    holes = truth.copy()
    holes[[20, 30, 40], [20, 25, 30]] = 0  # pinholes inside the square
    np.testing.assert_array_equal(seg.closing(holes, ksize=3, shape="rect"), truth)


def test_erode_dilate_change_area_and_keep_edge_objects():
    mask = np.zeros((20, 20), np.uint8)
    mask[5:15, 5:15] = 255
    assert np.count_nonzero(seg.erode(mask, 3, "rect")) == 8 * 8
    assert np.count_nonzero(seg.dilate(mask, 3, "rect")) == 12 * 12
    full = np.full((10, 10), 255, np.uint8)  # touches every border
    np.testing.assert_array_equal(seg.erode(full, 5), full)


@pytest.mark.parametrize(
    "kwargs, match",
    [
        ({"ksize": 2}, "Kernel size"),
        ({"shape": "disk"}, "shape"),
        ({"iterations": 0}, "iterations"),
    ],
)
def test_morphology_validation(kwargs, match):
    with pytest.raises(ValueError, match=match):
        seg.opening(_scene()[1], **kwargs)


def test_morphology_rejects_bgr():
    with pytest.raises(ValueError, match="single-channel"):
        seg.dilate(np.zeros((5, 5, 3), np.uint8))


def test_mask_iou():
    a = np.zeros((4, 4), np.uint8)
    b = a.copy()
    assert seg.mask_iou(a, b) == 1.0  # both empty
    a[0, :2] = 255
    b[0, 1:3] = 1  # any non-zero counts as foreground
    assert seg.mask_iou(a, b) == pytest.approx(1 / 3)
    with pytest.raises(ValueError, match="differ"):
        seg.mask_iou(a, b[:2])


# --- pipeline integration ---------------------------------------------------------------


def test_segmentation_pipeline_from_json(tmp_path):
    img, truth = _scene()
    noisy = _noisy(img, sigma=15)
    noisy[3, 3] = 255  # salt speck removed by the opening step
    config = tmp_path / "seg.json"
    steps = [{"op": "gaussian", "ksize": 3}, {"op": "otsu"}, {"op": "open", "ksize": 3}]
    config.write_text(json.dumps({"steps": steps}))
    mask = pp.apply_pipeline(noisy, pp.load_pipeline(config), seg.OPERATIONS)
    assert seg.mask_iou(mask, truth) > 0.97
    assert mask[3, 3] == 0


def test_default_pipeline_ops_exclude_segmentation():
    with pytest.raises(ValueError, match="unknown op 'otsu'"):
        pp.apply_pipeline(_scene()[0], [{"op": "otsu"}])


def test_example_config_runs():
    from pathlib import Path

    config = Path(__file__).parents[1] / "examples" / "segmentation.json"
    img, truth = _scene()
    mask = pp.apply_pipeline(_noisy(img), pp.load_pipeline(config), seg.OPERATIONS)
    assert seg.mask_iou(mask, truth) > 0.95
