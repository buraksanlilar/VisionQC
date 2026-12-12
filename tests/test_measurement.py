import math

import numpy as np
import pytest

from visionqc import detection as det
from visionqc import measurement as ms
from visionqc import synthetic as syn

SIZE = (300, 300)
C = (150.3, 149.6)  # sub-pixel centre: avoids edges falling exactly on pixel boundaries


def _measure_one(mask):
    (m,) = ms.measure(mask, det.find_objects(mask))
    return m


def _angle_diff(a, b):
    return (a - b + 90) % 180 - 90


# --- synthetic renderer -----------------------------------------------------------------


def test_disc_mask_area_and_centre():
    mask = syn.disc_mask(SIZE, C, 60)
    assert np.count_nonzero(mask) == pytest.approx(math.pi * 60**2, rel=0.002)
    ys, xs = np.nonzero(mask)
    assert (xs.mean(), ys.mean()) == pytest.approx(C, abs=0.05)


def test_rectangle_points_angle_is_ccw_on_screen():
    pts = syn.rectangle_points((0, 0), 10, 2, angle=30)
    right_end = (pts[1] + pts[2]) / 2  # middle of the +length side
    assert right_end[0] > 0 and right_end[1] < 0  # right and up on screen (y down)
    assert np.linalg.norm(pts[1] - pts[0]) == pytest.approx(10)


@pytest.mark.parametrize(
    "call",
    [
        lambda: syn.disc_mask((10, 10), (5, 5), 0),
        lambda: syn.disc_mask((10, 0), (5, 5), 3),
        lambda: syn.polygon_mask((10, 10), [(1, 1), (2, 2)]),
        lambda: syn.polygon_mask((10, 10), [(1, 1), (5, 1), (3, 4)], supersample=0),
    ],
)
def test_synthetic_validation(call):
    with pytest.raises(ValueError):
        call()


# --- measurements against analytic values ----------------------------------------------


@pytest.mark.parametrize("angle", [0, 12, 33, 45, 78, 90, 135])
def test_rectangle_measurements(angle):
    m = _measure_one(syn.polygon_mask(SIZE, syn.rectangle_points(C, 160, 60, angle)))
    assert m.area == pytest.approx(160 * 60, rel=0.01)
    assert m.perimeter == pytest.approx(440, rel=0.02)
    assert m.length == pytest.approx(160, abs=1.2)
    assert m.width == pytest.approx(60, abs=1.2)
    assert m.aspect_ratio == pytest.approx(160 / 60, rel=0.03)
    assert _angle_diff(m.angle, angle) == pytest.approx(0, abs=0.5)
    assert m.center == pytest.approx(C, abs=0.3)
    assert ms.classify_shape(m) == "rectangle"


@pytest.mark.parametrize("radius", [20, 40, 80])
def test_disc_measurements(radius):
    m = _measure_one(syn.disc_mask(SIZE, C, radius))
    assert m.area == pytest.approx(math.pi * radius**2, rel=0.01)
    assert m.perimeter == pytest.approx(2 * math.pi * radius, rel=0.02)
    assert m.length == pytest.approx(2 * radius, abs=1.2)
    assert m.aspect_ratio == pytest.approx(1, abs=0.03)
    assert m.circularity == pytest.approx(1, abs=0.05)
    assert m.solidity > 0.97
    assert m.center == pytest.approx(C, abs=0.1)
    assert ms.classify_shape(m) == "circle"


def test_ellipse_measurements():
    a, b, angle = 100, 40, 115
    m = _measure_one(syn.polygon_mask(SIZE, syn.ellipse_points(C, a, b, angle)))
    ramanujan = math.pi * (3 * (a + b) - math.sqrt((3 * a + b) * (a + 3 * b)))
    assert m.area == pytest.approx(math.pi * a * b, rel=0.01)
    assert m.perimeter == pytest.approx(ramanujan, rel=0.02)
    assert m.length == pytest.approx(2 * a, abs=1.2)
    assert m.width == pytest.approx(2 * b, abs=1.2)
    assert _angle_diff(m.angle, angle) == pytest.approx(0, abs=0.5)
    assert ms.classify_shape(m) == "ellipse"


def test_triangle_and_square_classes():
    tri = [(150.3, 69.7), (70.3, 209.7), (230.3, 209.7)]
    m = _measure_one(syn.polygon_mask(SIZE, tri))
    assert m.area == pytest.approx(0.5 * 160 * 140, rel=0.01)
    assert m.center == pytest.approx((150.3, (69.7 + 2 * 209.7) / 3), abs=0.3)
    assert ms.classify_shape(m) == "triangle"
    sq = _measure_one(syn.polygon_mask(SIZE, syn.rectangle_points(C, 90, 90, 20)))
    assert ms.classify_shape(sq) == "square"


def test_concave_shape_is_other():
    # L-shape: concave, so solidity = area / hull area < 1 (both known analytically).
    pts = [
        (60.3, 60.4),
        (240.3, 60.4),
        (240.3, 120.4),
        (120.3, 120.4),
        (120.3, 240.4),
        (60.3, 240.4),
    ]
    m = _measure_one(syn.polygon_mask(SIZE, pts))
    true_area = 180 * 60 + 60 * 120
    hull_area = 180 * 180 - 0.5 * 120 * 120
    assert m.area == pytest.approx(true_area, rel=0.01)
    assert m.solidity == pytest.approx(true_area / hull_area, abs=0.02)
    assert ms.classify_shape(m) == "other"


def test_area_excludes_holes_and_islands():
    ring = syn.disc_mask(SIZE, C, 80) & ~syn.disc_mask(SIZE, C, 50)
    island = syn.disc_mask(SIZE, C, 20)  # inside the hole: a separate object
    mask = ring | island
    objects = det.find_objects(mask)
    results = ms.measure(mask, objects)
    areas = sorted(r.area for r in results)
    assert areas[0] == pytest.approx(math.pi * 20**2, rel=0.02)
    assert areas[1] == pytest.approx(math.pi * (80**2 - 50**2), rel=0.01)


def test_measurement_order_matches_objects():
    mask = syn.disc_mask(SIZE, (60.2, 60.3), 20) | syn.disc_mask(SIZE, (220.4, 200.1), 35)
    objects = det.find_objects(mask)
    results = ms.measure(mask, objects)
    for obj, r in zip(objects, results, strict=True):
        assert r.center == pytest.approx(obj.centroid, abs=0.5)


def test_distances():
    c1, c2, c3 = (60.2, 60.3), (220.4, 200.1), (60.2, 240.7)
    mask = sum(syn.disc_mask(SIZE, c, 20) for c in (c1, c2, c3)).astype(np.uint8)
    results = ms.measure(mask, det.find_objects(mask))
    assert len(results) == 3
    d = ms.distance_matrix(results)
    assert d.shape == (3, 3) and np.allclose(d, d.T) and np.allclose(np.diag(d), 0)
    centres = [r.center for r in results]
    truth = sorted([math.dist(c1, c2), math.dist(c1, c3), math.dist(c2, c3)])
    measured = sorted([d[0, 1], d[0, 2], d[1, 2]])
    assert measured == pytest.approx(truth, abs=0.2)
    assert ms.distance(results[0], results[1]) == pytest.approx(math.dist(*centres[:2]))
    assert ms.distance_matrix([]).shape == (0, 0)


def test_single_pixel_object():
    mask = np.zeros((10, 10), np.uint8)
    mask[4, 6] = 255
    m = _measure_one(mask)
    assert m.area == 1 and m.center == (6.0, 4.0)
    assert m.perimeter == 0 and m.circularity == 0 and m.aspect_ratio == math.inf
    assert ms.classify_shape(m) == "other"


# --- validation and annotation ----------------------------------------------------------


def test_measure_rejects_objects_from_another_mask():
    mask = syn.disc_mask(SIZE, C, 20)
    objects = det.find_objects(mask)
    with pytest.raises(ValueError, match="does not lie on the mask"):
        ms.measure(np.zeros_like(mask), objects)
    with pytest.raises(ValueError, match="epsilon"):
        ms.measure(mask, objects, vertex_epsilon=0)


def test_annotate_measurements():
    mask = syn.disc_mask(SIZE, C, 40)
    results = ms.measure(mask, det.find_objects(mask))
    before = mask.copy()
    out = ms.annotate_measurements(mask, results, ["circle"])
    assert out.shape == (*SIZE, 3)
    np.testing.assert_array_equal(mask, before)
    with pytest.raises(ValueError, match="same length"):
        ms.annotate_measurements(mask, results, ["a", "b"])
