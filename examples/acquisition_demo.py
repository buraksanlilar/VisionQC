"""Phase 01 demo: load images from a folder and frames from a video, no camera needed.

Usage:
    python examples/acquisition_demo.py            # synthetic images + video in a temp dir
    python examples/acquisition_demo.py --show     # also display them
    python examples/acquisition_demo.py --camera 0 # read 30 frames from camera 0
"""

import argparse
import tempfile
from pathlib import Path

import cv2
import numpy as np

from visionqc.acquisition import iter_frames, iter_images, show, video_info


def make_synthetic_data(folder: Path) -> Path:
    """Write three synthetic images, one corrupted file and a 20-frame video. Return video path."""
    rng = np.random.default_rng(seed=0)
    for i, color in enumerate([(255, 0, 0), (0, 255, 0), (0, 0, 255)]):
        img = np.full((120, 160, 3), 40, dtype=np.uint8)
        cv2.circle(img, (80, 60), 30, color, -1)
        img = cv2.add(img, rng.integers(0, 20, img.shape, dtype=np.uint8))
        cv2.imwrite(str(folder / f"part_{i}.png"), img)
    (folder / "part_broken.png").write_bytes(b"corrupted")

    video = folder / "line.avi"
    writer = cv2.VideoWriter(str(video), cv2.VideoWriter_fourcc(*"MJPG"), 15.0, (160, 120))
    for x in range(20, 140, 6):
        frame = np.zeros((120, 160, 3), dtype=np.uint8)
        cv2.rectangle(frame, (x, 40), (x + 20, 80), (0, 200, 255), -1)
        writer.write(frame)
    writer.release()
    return video


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--show", action="store_true", help="display images and frames")
    parser.add_argument("--camera", type=int, help="camera index to read instead of the video")
    args = parser.parse_args()

    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        video = make_synthetic_data(folder)

        print("Images:")
        for path, img in iter_images(folder):
            print(f"  {path.name}: shape={img.shape} dtype={img.dtype}")
            if args.show:
                show(img, path.name)

        source = video if args.camera is None else args.camera
        print(f"Video source: {source if args.camera is not None else video.name}")
        print(f"  metadata (reported by backend): {video_info(source)}")
        n = 0
        for frame in iter_frames(source, max_frames=30):
            n += 1
            if args.show and show(frame, "frame", wait_ms=60) == 27:  # Esc stops
                break
        print(f"  frames read: {n}")


if __name__ == "__main__":
    main()
