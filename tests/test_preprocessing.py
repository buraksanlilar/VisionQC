import json

import cv2
import numpy as np
import pytest

from visionqc import preprocessing as pp


def _clean_gray(h: int = 64, w: int = 64) -> np.ndarray:
    """Dark background with a bright square: known content for noise/contrast tests."""
    img = np.full((h, w), 60, dtype=np.uint8)
    img[16:48, 16:48] = 180
    return img


def _gaussian_noisy(img: np.ndarray, sigma: float = 20.0) -> np.ndarray:
    rng = np.random.default_rng(0)
    noise = rng.normal(0, sigma, img.shape)
    return np.clip(img.astype(np.float64) + noise, 0, 255).astype(np.uint8)


def _salt_pepper(img: np.ndarray, fraction: float = 0.05) -> np.ndarray:
    rng = np.random.default_rng(1)
    out = img.copy()
    mask = rng.random(img.shape[:2])
    out[mask < fraction / 2] = 0
    out[mask > 1 - fraction / 2] = 255
    return out


def _mse(a: np.ndarray, b: np.ndarray) -> float:
    return float(np.mean((a.astype(np.float64) - b.astype(np.float64)) ** 2))


def test_to_gray():
    bgr = np.zeros((10, 20, 3), dtype=np.uint8)
    bgr[:] = (255, 255, 255)
    gray = pp.to_gray(bgr)
    assert gray.shape == (10, 20) and np.all(gray == 255)
    g = _clean_gray()
    out = pp.to_gray(g)
    np.testing.assert_array_equal(out, g)
    assert out is not g


@pytest.mark.parametrize(
    "params, expected",
    [
        ({"scale": 0.5}, (32, 50)),
        ({"width": 50}, (32, 50)),
        ({"height": 32}, (32, 50)),
        ({"width": 30, "height": 30}, (30, 30)),
    ],
)
def test_resize_sizes(params, expected):
    img = np.zeros((64, 100, 3), dtype=np.uint8)
    assert pp.resize(img, **params).shape[:2] == expected


@pytest.mark.parametrize(
    "params",
    [
        {},
        {"scale": 0.5, "width": 10},
        {"scale": -1},
        {"width": 0},
        {"width": 10.5},
        {"scale": 1000},
        {"scale": 0.5, "interpolation": "magic"},
    ],
)
def test_resize_invalid(params):
    with pytest.raises(ValueError):
        pp.resize(np.zeros((64, 100), dtype=np.uint8), **params)


def test_gaussian_blur_reduces_gaussian_noise():
    clean = _clean_gray()
    noisy = _gaussian_noisy(clean)
    assert _mse(pp.gaussian_blur(noisy, ksize=5), clean) < _mse(noisy, clean) / 2


def test_median_removes_salt_and_pepper_better_than_gaussian():
    clean = _clean_gray()
    noisy = _salt_pepper(clean)
    median_err = _mse(pp.median_blur(noisy, ksize=3), clean)
    assert median_err < _mse(pp.gaussian_blur(noisy, ksize=3), clean)
    assert median_err < _mse(noisy, clean) / 10


def test_bilateral_reduces_noise_and_keeps_edge():
    clean = _clean_gray()
    noisy = _gaussian_noisy(clean, sigma=10)
    out = pp.bilateral_filter(noisy, diameter=9, sigma_color=50, sigma_space=50)
    assert _mse(out, clean) < _mse(noisy, clean)
    # step at the square border stays a strong edge (Gaussian of same size smears it more)
    edge = lambda im: abs(int(im[32, 17]) - int(im[32, 14]))  # noqa: E731
    assert edge(out) > edge(pp.gaussian_blur(noisy, ksize=9))


def test_denoise_reduces_gaussian_noise_gray_and_color():
    clean = _clean_gray()
    noisy = _gaussian_noisy(clean)
    assert _mse(pp.denoise(noisy, strength=20), clean) < _mse(noisy, clean) / 4
    noisy_bgr = cv2.cvtColor(noisy, cv2.COLOR_GRAY2BGR)
    assert pp.denoise(noisy_bgr).shape == noisy_bgr.shape


def test_equalize_hist_spreads_low_contrast_range():
    low = np.tile(np.arange(100, 140, dtype=np.uint8), (40, 1))  # values 100..139 only
    out = pp.equalize_hist(low)
    assert out.min() < 20 and out.max() == 255


def test_clahe_increases_local_contrast():
    low = (_clean_gray() // 4 + 100).astype(np.uint8)  # 115 vs 145: weak contrast
    out = pp.clahe(low, clip_limit=4.0, tile_grid_size=2)
    assert out.std() > low.std()


@pytest.mark.parametrize("func", [pp.equalize_hist, pp.clahe])
def test_contrast_ops_on_color_keep_gray_pixels_gray(func):
    gray_bgr = cv2.cvtColor(_clean_gray() // 2 + 60, cv2.COLOR_GRAY2BGR)
    out = func(gray_bgr)
    assert out.shape == gray_bgr.shape
    # luminance-only processing must not introduce color casts (allow LAB round-off)
    assert int(np.abs(out.astype(int) - out[:, :, [1, 2, 0]].astype(int)).max()) <= 2


def test_brightness_contrast_arithmetic_and_saturation():
    img = np.array([[0, 100, 200]], dtype=np.uint8)
    np.testing.assert_array_equal(pp.brightness_contrast(img, alpha=1.5, beta=10), [[10, 160, 255]])
    np.testing.assert_array_equal(pp.brightness_contrast(img, alpha=1.0, beta=-50), [[0, 50, 150]])


@pytest.mark.parametrize(
    "image",
    [
        np.zeros((0, 0), dtype=np.uint8),
        np.zeros((10, 10), dtype=np.float32),
        np.zeros((10, 10, 4), dtype=np.uint8),
        [[1, 2], [3, 4]],
    ],
)
def test_invalid_images_rejected(image):
    with pytest.raises(ValueError):
        pp.gaussian_blur(image)


@pytest.mark.parametrize(
    "func, params",
    [
        (pp.gaussian_blur, {"ksize": 4}),
        (pp.gaussian_blur, {"ksize": 5, "sigma": -1}),
        (pp.median_blur, {"ksize": 1}),
        (pp.bilateral_filter, {"diameter": 0}),
        (pp.clahe, {"clip_limit": 0}),
        (pp.clahe, {"tile_grid_size": 0}),
        (pp.brightness_contrast, {"alpha": -1}),
        (pp.denoise, {"strength": 0}),
    ],
)
def test_invalid_parameters_rejected(func, params):
    with pytest.raises(ValueError):
        func(_clean_gray(), **params)


def test_apply_pipeline_matches_manual_calls():
    noisy = cv2.cvtColor(_gaussian_noisy(_clean_gray()), cv2.COLOR_GRAY2BGR)
    steps = [
        {"op": "gray"},
        {"op": "median", "ksize": 5},
        {"op": "clahe", "clip_limit": 2.0},
        {"op": "resize", "scale": 0.5},
    ]
    expected = pp.resize(pp.clahe(pp.median_blur(pp.to_gray(noisy), 5), 2.0), scale=0.5)
    np.testing.assert_array_equal(pp.apply_pipeline(noisy, steps), expected)


def test_apply_pipeline_empty_returns_input():
    img = _clean_gray()
    np.testing.assert_array_equal(pp.apply_pipeline(img, []), img)


@pytest.mark.parametrize(
    "step, match",
    [
        ({"op": "sharpen"}, "unknown op"),
        ({"ksize": 3}, "string 'op'"),
        ("gaussian", "string 'op'"),
        ({"op": "gaussian", "size": 3}, "invalid parameters"),
        ({"op": "gaussian", "ksize": 4}, "odd integer"),
        ({"op": "brightness_contrast", "alpha": "2"}, "invalid parameters"),
    ],
)
def test_apply_pipeline_errors_name_the_step(step, match):
    with pytest.raises(ValueError, match=match) as info:
        pp.apply_pipeline(_clean_gray(), [{"op": "gray"}, step])
    assert "Step 1" in str(info.value)


def test_load_pipeline_roundtrip(tmp_path):
    steps = [{"op": "gaussian", "ksize": 3}, {"op": "equalize"}]
    path = tmp_path / "pipe.json"
    path.write_text(json.dumps({"steps": steps}), encoding="utf-8")
    assert pp.load_pipeline(path) == steps


@pytest.mark.parametrize(
    "content, match",
    [
        ("{not json", "Invalid JSON"),
        ('{"steps": {"op": "gray"}}', "'steps' list"),
        ("[1, 2]", "'steps' list"),
    ],
)
def test_load_pipeline_invalid(tmp_path, content, match):
    path = tmp_path / "pipe.json"
    path.write_text(content, encoding="utf-8")
    with pytest.raises(ValueError, match=match):
        pp.load_pipeline(path)


def test_load_pipeline_missing_and_too_large(tmp_path, monkeypatch):
    with pytest.raises(FileNotFoundError):
        pp.load_pipeline(tmp_path / "missing.json")
    path = tmp_path / "big.json"
    path.write_text('{"steps": []}', encoding="utf-8")
    monkeypatch.setattr(pp, "MAX_CONFIG_BYTES", 5)
    with pytest.raises(ValueError, match="too large"):
        pp.load_pipeline(path)


def test_example_config_runs():
    from pathlib import Path

    config = Path(__file__).parents[1] / "examples" / "preprocessing.json"
    out = pp.apply_pipeline(_gaussian_noisy(_clean_gray()), pp.load_pipeline(config))
    assert out.dtype == np.uint8


def test_side_by_side():
    gray = _clean_gray(64, 64)
    bgr = np.zeros((32, 64, 3), dtype=np.uint8)
    out = pp.side_by_side([gray, bgr], labels=["a", "b"], height=64)
    assert out.shape == (64, 64 + 128, 3)
    with pytest.raises(ValueError):
        pp.side_by_side([])
    with pytest.raises(ValueError):
        pp.side_by_side([gray], labels=["a", "b"])
