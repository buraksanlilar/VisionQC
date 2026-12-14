import cv2
import numpy as np
import pytest

from visionqc import pcb

# Synthetic binarised board (copper black on white), like DeepPCB pairs.
SIZE = 200


def _template() -> np.ndarray:
    img = np.full((SIZE, SIZE), 255, np.uint8)
    img[56:64, 10:190] = 0  # trace A
    img[96:104, 10:190] = 0  # trace B
    cv2.circle(img, (150, 150), 20, 0, -1)  # pad
    return img


def _defect(kind: str) -> tuple[np.ndarray, tuple[int, int, int, int]]:
    """Template with one defect and the defect's tight box (x1, y1, x2, y2)."""
    img = _template()
    if kind == "open":
        img[56:64, 50:60] = 255
        return img, (50, 56, 60, 64)
    if kind == "short":
        img[64:96, 120:128] = 0
        return img, (120, 64, 128, 96)
    if kind == "spur":
        img[46:56, 90:98] = 0
        return img, (90, 46, 98, 56)
    if kind == "copper":
        cv2.circle(img, (40, 140), 6, 0, -1)
        return img, (34, 134, 47, 147)
    if kind == "pin-hole":
        cv2.circle(img, (150, 150), 6, 255, -1)
        return img, (144, 144, 157, 157)
    if kind == "mousebite":
        cv2.circle(img, (70, 104), 6, 255, -1)  # 6 px deep into the 8 px trace
        return img, (64, 98, 77, 104)
    raise ValueError(kind)


@pytest.mark.parametrize("kind", pcb.CLASSES)
def test_each_defect_kind_is_detected_and_classified(kind):
    test, (x1, y1, x2, y2) = _defect(kind)
    result = pcb.inspect_pair(test, _template())
    assert [d.label for d in result.defects] == [kind]
    d = result.defects[0]
    assert d.severity == pcb.SEVERITY[kind]
    assert d.reason
    truth = np.array([[x1 - 10, y1 - 10, x2 + 10, y2 + 10, pcb.CLASSES.index(kind) + 1]])
    assert pcb.match(result.defects, truth) == [(0, 0)]


def test_identical_pair_has_no_defects():
    result = pcb.inspect_pair(_template(), _template())
    assert result.defects == ()
    assert not result.extra.any() and not result.missing.any()


def test_shallow_bite_below_min_thickness_is_not_reported():
    test = _template()
    cv2.circle(test, (70, 104), 4, 255, -1)  # ~3 px deep: a documented limit
    assert pcb.inspect_pair(test, _template()).defects == ()


def test_one_pixel_edge_offset_is_tolerated():
    test = _template()
    test[55, 10:190] = 0  # trace A one pixel wider
    assert pcb.inspect_pair(test, _template(), align=False).defects == ()


def test_alignment_recovers_shift_and_keeps_detection():
    test, _ = _defect("copper")
    shifted = np.roll(test, (6, -5), axis=(0, 1))
    result = pcb.inspect_pair(shifted, _template())
    assert result.shift == pytest.approx((-5, 6), abs=0.3)
    assert [d.label for d in result.defects] == ["copper"]
    unaligned = pcb.inspect_pair(shifted, _template(), align=False)
    assert len(unaligned.defects) > 1  # the shift alone produces false regions


def test_alignment_rejects_shift_that_does_not_help():
    image, shift = pcb.align_translation(_template(), _template())
    assert shift == (0.0, 0.0)
    np.testing.assert_array_equal(image, _template())


def test_inspect_pair_validates_parameters():
    with pytest.raises(ValueError, match="min_thickness"):
        pcb.inspect_pair(_template(), _template(), min_thickness=0)
    with pytest.raises(ValueError, match="pad"):
        pcb.inspect_pair(_template(), _template(), pad=-1)
    with pytest.raises(ValueError, match="differ in size"):
        pcb.inspect_pair(_template()[:100], _template(), align=False)


def test_classify_rejects_unknown_polarity():
    region = np.zeros((SIZE, SIZE), bool)
    region[10:14, 10:14] = True
    with pytest.raises(ValueError, match="polarity"):
        pcb.classify(region, region, region, "both")


# --- dataset files --------------------------------------------------------------------------


def _write_dataset(root, line="g/1/00001.jpg g/1_not/00001.txt", ann="10 20 40 50 3\n"):
    (root / "g" / "1").mkdir(parents=True)
    (root / "g" / "1_not").mkdir()
    (root / "test.txt").write_text(line, encoding="utf-8")
    (root / "g" / "1_not" / "00001.txt").write_text(ann, encoding="utf-8")


def test_load_split_and_annotations(tmp_path):
    _write_dataset(tmp_path)
    [s] = pcb.load_split(tmp_path, "test")
    assert s.name == "00001"
    assert s.test.name == "00001_test.jpg" and s.template.name == "00001_temp.jpg"
    np.testing.assert_array_equal(pcb.read_annotations(s.annotation), [[10, 20, 40, 50, 3]])


def test_annotations_accept_commas(tmp_path):
    path = tmp_path / "a.txt"
    path.write_text("1,2,30,40,6\n\n", encoding="utf-8")
    np.testing.assert_array_equal(pcb.read_annotations(path), [[1, 2, 30, 40, 6]])


@pytest.mark.parametrize("ann", ["10 20 40 50\n", "10 20 5 50 1\n", "0 0 10 10 7\n", "a b c d e\n"])
def test_bad_annotations_rejected(tmp_path, ann):
    path = tmp_path / "a.txt"
    path.write_text(ann, encoding="utf-8")
    with pytest.raises(ValueError):
        pcb.read_annotations(path)


def test_load_split_rejects_path_traversal(tmp_path):
    root = tmp_path / "data"
    root.mkdir()
    _write_dataset(root, line="../../evil.jpg g/1_not/00001.txt")
    with pytest.raises(ValueError, match="escapes"):
        pcb.load_split(root, "test")


def test_load_split_rejects_bad_split_and_lines(tmp_path):
    with pytest.raises(ValueError, match="split"):
        pcb.load_split(tmp_path, "train")
    _write_dataset(tmp_path, line="only_one_field.jpg")
    with pytest.raises(ValueError, match="line 1"):
        pcb.load_split(tmp_path, "test")


# --- evaluation -----------------------------------------------------------------------------


def _det(box, label="open"):
    return pcb.PcbDefect(box, label, pcb.SEVERITY[label], 10, "missing", "")


def test_box_iou():
    assert pcb.box_iou((0, 0, 10, 10), (0, 0, 10, 10)) == 1.0
    assert pcb.box_iou((0, 0, 10, 10), (5, 0, 15, 10)) == pytest.approx(50 / 150)
    assert pcb.box_iou((0, 0, 10, 10), (20, 20, 30, 30)) == 0.0


def test_match_is_greedy_in_truth_order_and_one_to_one():
    truth = np.array([[0, 0, 10, 10, 1], [0, 0, 10, 10, 1]])
    defects = [_det((0, 0, 10, 10))]
    assert pcb.match(defects, truth) == [(0, 0)]
    # The DeepPCB script requires IoU strictly greater than the threshold.
    assert pcb.match([_det((5, 0, 15, 10))], truth[:1], iou=50 / 150) == []


def test_evaluate_counts():
    truth = np.array([[0, 0, 10, 10, 1], [50, 50, 60, 60, 2]])
    defects = (_det((0, 0, 10, 10), "open"), _det((50, 50, 60, 60), "spur"),
               _det((100, 100, 110, 110), "copper"))  # fmt: skip
    e = pcb.evaluate([(defects, truth)])
    assert e["detection"][:2] == pytest.approx((2 / 3, 1.0))
    assert e["classified"][:2] == pytest.approx((1 / 3, 0.5))
    assert e["confusion"][1, pcb.CLASSES.index("spur")] == 1
    assert e["recall_per_class"]["open"] == 1.0
