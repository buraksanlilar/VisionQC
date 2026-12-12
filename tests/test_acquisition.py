import logging

import cv2
import numpy as np
import pytest

from visionqc.acquisition import iter_frames, iter_images, load_image, video_info


def _synthetic_bgr(h: int = 40, w: int = 60) -> np.ndarray:
    img = np.zeros((h, w, 3), dtype=np.uint8)
    img[:, : w // 2] = (255, 0, 0)  # left half blue (BGR)
    img[:, w // 2 :] = (0, 0, 255)  # right half red
    return img


def _write_png(path, img):
    ok, buf = cv2.imencode(".png", img)
    assert ok
    path.write_bytes(buf.tobytes())


def test_load_image_roundtrip_bgr_and_gray(tmp_path):
    img = _synthetic_bgr()
    path = tmp_path / "a.png"
    _write_png(path, img)

    loaded = load_image(path)
    assert loaded.shape == (40, 60, 3) and loaded.dtype == np.uint8
    np.testing.assert_array_equal(loaded, img)  # PNG is lossless, BGR order preserved

    gray = load_image(path, grayscale=True)
    assert gray.shape == (40, 60)


def test_load_image_non_ascii_path(tmp_path):
    path = tmp_path / "görüntü_ışık.png"
    _write_png(path, _synthetic_bgr())
    assert load_image(path).shape == (40, 60, 3)


def test_load_image_missing(tmp_path):
    with pytest.raises(FileNotFoundError):
        load_image(tmp_path / "nope.png")


@pytest.mark.parametrize(
    "content, match",
    [
        (b"", "empty"),
        (b"this is not an image", "Cannot decode"),
    ],
)
def test_load_image_invalid_content(tmp_path, content, match):
    path = tmp_path / "bad.png"
    path.write_bytes(content)
    with pytest.raises(ValueError, match=match):
        load_image(path)


def test_load_image_truncated_png(tmp_path):
    ok, buf = cv2.imencode(".png", _synthetic_bgr())
    path = tmp_path / "truncated.png"
    path.write_bytes(buf.tobytes()[: len(buf) // 2])
    with pytest.raises(ValueError, match="Cannot decode"):
        load_image(path)


def test_load_image_directory_and_size_limit(tmp_path):
    with pytest.raises(ValueError, match="Not a file"):
        load_image(tmp_path)
    path = tmp_path / "a.png"
    _write_png(path, _synthetic_bgr())
    with pytest.raises(ValueError, match="too large"):
        load_image(path, max_bytes=10)


def test_iter_images_sorted_filtered_and_skips_bad(tmp_path, caplog):
    _write_png(tmp_path / "b.png", _synthetic_bgr())
    _write_png(tmp_path / "a.PNG", _synthetic_bgr())
    (tmp_path / "c.png").write_bytes(b"garbage")
    (tmp_path / "notes.txt").write_text("ignored")
    (tmp_path / "sub").mkdir()

    with caplog.at_level(logging.WARNING):
        names = [p.name for p, _ in iter_images(tmp_path)]

    assert names == ["a.PNG", "b.png"]
    assert "c.png" in caplog.text


def test_iter_images_not_a_directory(tmp_path):
    with pytest.raises(NotADirectoryError):
        list(iter_images(tmp_path / "missing"))


@pytest.fixture
def video_path(tmp_path):
    path = tmp_path / "test.avi"
    writer = cv2.VideoWriter(str(path), cv2.VideoWriter_fourcc(*"MJPG"), 10.0, (64, 48))
    assert writer.isOpened()
    for i in range(12):
        frame = np.full((48, 64, 3), i * 20, dtype=np.uint8)
        writer.write(frame)
    writer.release()
    return path


def test_iter_frames_reads_all_frames(video_path):
    frames = list(iter_frames(video_path))
    assert len(frames) == 12
    assert frames[0].shape == (48, 64, 3) and frames[0].dtype == np.uint8
    # MJPG is lossy: check brightness ordering, not exact values
    assert frames[0].mean() < frames[-1].mean()


def test_iter_frames_max_frames(video_path):
    assert len(list(iter_frames(video_path, max_frames=5))) == 5


def test_video_info(video_path):
    info = video_info(video_path)
    assert (info["width"], info["height"]) == (64, 48)
    assert info["fps"] == pytest.approx(10.0)
    assert info["frame_count"] == 12


@pytest.mark.parametrize("source", [-1, True])
def test_invalid_camera_index(source):
    with pytest.raises(ValueError, match="camera index"):
        list(iter_frames(source))


def test_iter_frames_missing_and_corrupted(tmp_path):
    with pytest.raises(FileNotFoundError):
        list(iter_frames(tmp_path / "missing.avi"))
    bad = tmp_path / "bad.avi"
    bad.write_bytes(b"not a video")
    with pytest.raises(ValueError, match="Cannot open"):
        list(iter_frames(bad))
