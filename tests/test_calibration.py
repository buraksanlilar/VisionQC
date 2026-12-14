import cv2
import numpy as np
import pytest

from visionqc import calibration as cal
from visionqc import synthetic as syn

SIZE = (240, 320)
K = np.array([[400.0, 0, 161.3], [0, 400.0, 118.7], [0, 0, 1]])
D = np.array([-0.2, 0.06, 0.001, -0.0008, 0.0])
PATTERN = (7, 4)  # odd columns + rows: corner order is unique
SQUARE = 10.0
SS = 2
RAYS = syn.camera_rays(K, D, SIZE, SS)
CENTRE = np.array([(PATTERN[0] - 1) * SQUARE / 2, (PATTERN[1] - 1) * SQUARE / 2, 0])


def _pose(rx, ry, rz, tx=0.0, ty=0.0, tz=135.0):
    rvec = np.deg2rad([rx, ry, rz])
    tvec = np.array([tx, ty, tz]) - cv2.Rodrigues(rvec)[0] @ CENTRE
    return rvec, tvec


# Board fills about half the image width; tilted and shifted views constrain the distortion.
POSES = [
    _pose(0, 0, 0),
    _pose(25, 0, 5, 12, -8),
    _pose(-25, 5, -5, -12, 8),
    _pose(0, 25, 10, 8, 10, 145),
    _pose(5, -25, -10, -8, -10, 145),
    _pose(20, 20, 0, 0, 0, 150),
    _pose(-20, -20, 15, 10, 0, 140),
    _pose(-15, 20, -15, -10, 8, 130),
    _pose(0, 0, 0, 20, 15, 140),
]


def _view(rvec, tvec, noise=1.0, seed=0):
    img = syn.render_plane(syn.chessboard_plane(PATTERN, SQUARE), RAYS, rvec, tvec, SS)
    rng = np.random.default_rng(seed)
    return np.clip(img + rng.normal(0, noise, img.shape), 0, 255).astype(np.uint8)


def _truth(rvec, tvec):
    pts, _ = cv2.projectPoints(cal.board_points(PATTERN, SQUARE), rvec, tvec, K, D)
    return pts.reshape(-1, 2)


def _corner_error(found, truth):
    return np.linalg.norm(found - truth, axis=1).max()


@pytest.fixture(scope="module")
def calibration():
    return cal.calibrate([_view(*p, seed=i) for i, p in enumerate(POSES)], PATTERN, SQUARE)


# --- synthetic camera and corner detection ----------------------------------------------


def test_board_points_layout():
    pts = cal.board_points((3, 2), 5.0)
    assert pts.shape == (6, 3) and pts.dtype == np.float32
    assert pts[1].tolist() == [5, 0, 0] and pts[3].tolist() == [0, 5, 0]


def test_rendered_corners_match_projection():
    rvec, tvec = POSES[1]
    found = cal.find_corners(_view(rvec, tvec), PATTERN)
    assert found is not None and found.shape == (28, 2)
    assert _corner_error(found, _truth(rvec, tvec)) < 0.15


def test_corner_order_matches_board_points():
    for rvec, tvec in POSES:
        assert _corner_error(cal.find_corners(_view(rvec, tvec), PATTERN), _truth(rvec, tvec)) < 0.5


def test_corner_order_after_half_turn():
    rvec, tvec = POSES[1]
    rotated = np.rot90(_view(rvec, tvec), 2).copy()
    found = cal.find_corners(rotated, PATTERN)
    truth = np.array([SIZE[1] - 1, SIZE[0] - 1]) - _truth(rvec, tvec)
    assert _corner_error(found, truth) < 0.5  # numbering follows the board, not the image


def test_find_corners_none_without_board():
    assert cal.find_corners(np.full(SIZE, 128, np.uint8), PATTERN) is None


@pytest.mark.parametrize("pattern", [(1, 5), (5, 5), (3,), (2.0, 3)])
def test_pattern_validation(pattern):
    with pytest.raises(ValueError):
        cal.board_points(pattern, 1.0)


# --- calibration --------------------------------------------------------------------------


def test_calibration_recovers_camera(calibration):
    k = calibration.camera_matrix
    assert calibration.used == tuple(range(len(POSES)))
    assert calibration.rms < 0.1
    assert k[0, 0] == pytest.approx(400, rel=0.01) and k[1, 1] == pytest.approx(400, rel=0.01)
    assert k[0, 2] == pytest.approx(161.3, abs=2) and k[1, 2] == pytest.approx(118.7, abs=2)
    assert calibration.dist_coeffs[0] == pytest.approx(-0.2, abs=0.02)


def test_calibration_skips_views_without_board():
    images = [_view(*p) for p in POSES[:4]] + [np.full(SIZE, 128, np.uint8)]
    assert cal.calibrate(images, PATTERN, SQUARE).used == (0, 1, 2, 3)


def test_calibration_errors():
    blank = np.full(SIZE, 128, np.uint8)
    with pytest.raises(ValueError, match="need at least"):
        cal.calibrate([blank] * 3, PATTERN, SQUARE)
    with pytest.raises(ValueError, match="size"):
        cal.calibrate([blank, np.zeros((10, 10), np.uint8)], PATTERN, SQUARE)


def test_undistort_points_matches_ideal_projection():
    rvec, tvec = POSES[8]
    truth_cal = cal.Calibration(K, D, SIZE, 0.0, (), ())
    ideal, _ = cv2.projectPoints(cal.board_points(PATTERN, SQUARE), rvec, tvec, K, None)
    out = cal.undistort_points(_truth(rvec, tvec), truth_cal)
    np.testing.assert_allclose(out, ideal.reshape(-1, 2), atol=1e-4)


def test_undistort_image_straightens_board(calibration):
    rvec, tvec = POSES[8]  # shifted towards the image corner: strongest distortion
    corners = cal.find_corners(cal.undistort(_view(rvec, tvec), calibration), PATTERN)
    ideal, _ = cv2.projectPoints(cal.board_points(PATTERN, SQUARE), rvec, tvec, K, None)
    assert _corner_error(corners, ideal.reshape(-1, 2)) < 0.5  # vs ~3 px raw distortion
    assert _corner_error(_truth(rvec, tvec), ideal.reshape(-1, 2)) > 1.5


def test_undistort_rejects_wrong_size(calibration):
    with pytest.raises(ValueError):
        cal.undistort(np.zeros((10, 10), np.uint8), calibration)


# --- perspective correction and scale -----------------------------------------------------


def test_perspective_warp_restores_shape():
    rect = syn.polygon_mask((200, 200), syn.rectangle_points((100.3, 100.2), 120, 60))
    src = np.array([[0, 0], [199, 0], [199, 199], [0, 199]], np.float64)
    dst = np.array([[20, 10], [180, 40], [190, 170], [5, 190]], np.float64)
    tilted, _ = cal.perspective_warp(rect, src, dst, (200, 200))
    back, h = cal.perspective_warp(tilted, dst, src, (200, 200))
    restored = np.where(back > 127, 255, 0).astype(np.uint8)
    inter = np.count_nonzero(restored & rect)
    assert inter / np.count_nonzero(restored | rect) > 0.97
    assert h.shape == (3, 3)


def test_perspective_warp_validation():
    img = np.zeros((10, 10), np.uint8)
    with pytest.raises(ValueError):
        cal.perspective_warp(img, np.zeros((3, 2)), np.zeros((3, 2)), (10, 10))
    with pytest.raises(ValueError):
        cal.perspective_warp(img, np.zeros((4, 2)), np.zeros((5, 2)), (10, 10))


def test_pixels_per_unit_head_on():
    rays = syn.camera_rays(K, np.zeros(5), SIZE, SS)
    rvec, tvec = _pose(0, 0, 0, tz=200.0)  # scale f / Z = 2 px per unit
    img = syn.render_plane(syn.chessboard_plane(PATTERN, SQUARE), rays, rvec, tvec, SS)
    corners = cal.find_corners(img, PATTERN)
    assert cal.pixels_per_unit(corners, PATTERN, SQUARE) == pytest.approx(2.0, rel=0.002)


# --- persistence ---------------------------------------------------------------------------


def test_save_load_roundtrip(tmp_path, calibration):
    path = tmp_path / "cal.json"
    cal.save_calibration(path, calibration)
    loaded = cal.load_calibration(path)
    np.testing.assert_allclose(loaded.camera_matrix, calibration.camera_matrix)
    np.testing.assert_allclose(loaded.dist_coeffs, calibration.dist_coeffs)
    assert loaded.image_size == SIZE and loaded.used == calibration.used


@pytest.mark.parametrize(
    "text",
    [
        "not json",
        '{"camera_matrix": [[1, 0], [0, 1]]}',
        '{"image_size": [2, 2], "camera_matrix": [[1,0,0],[0,1,0],[0,0,1]], '
        '"dist_coeffs": [0, 0], "rms": 0, "per_view_errors": [], "used": []}',
    ],
)
def test_load_calibration_rejects_invalid(tmp_path, text):
    path = tmp_path / "bad.json"
    path.write_text(text, encoding="utf-8")
    with pytest.raises(ValueError):
        cal.load_calibration(path)
