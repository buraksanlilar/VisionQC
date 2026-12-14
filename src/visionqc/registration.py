"""Feature-based image registration: keypoints, descriptor matching, RANSAC homography.

``align(image, reference)`` estimates the homography that maps ``image`` onto ``reference``
and warps ``image`` into the reference frame. ORB (binary, Hamming distance) and SIFT (float,
L2 distance) are supported; matches pass Lowe's ratio test before RANSAC. Accuracy on
synthetically transformed boards is documented in ``docs/algorithms/registration.md``.
"""

from dataclasses import dataclass

import cv2
import numpy as np

from visionqc import preprocessing as pp

_NORMS = {"orb": cv2.NORM_HAMMING, "sift": cv2.NORM_L2}


@dataclass(frozen=True)
class Registration:
    """Result of ``align``.

    ``homography`` maps ``image`` pixel coordinates to ``reference`` coordinates;
    ``aligned`` is ``image`` warped into the reference frame (black where uncovered);
    ``keypoints`` counts features found in (image, reference); ``matches`` the matches that
    passed the ratio test, ``inliers`` those consistent with the RANSAC homography.
    """

    homography: np.ndarray
    aligned: np.ndarray
    keypoints: tuple[int, int]
    matches: int
    inliers: int


def _check_method(method: str) -> None:
    if method not in _NORMS:
        raise ValueError(f"Unknown method {method!r}; use {sorted(_NORMS)}")


def detect_features(
    image: np.ndarray, method: str = "orb", max_features: int = 2000
) -> tuple[tuple[cv2.KeyPoint, ...], np.ndarray | None]:
    """Keypoints and descriptors (``None`` when no keypoint is found) of the gray image."""
    _check_method(method)
    if isinstance(max_features, bool) or not isinstance(max_features, int) or max_features < 1:
        raise ValueError(f"max_features must be an integer >= 1, got {max_features!r}")
    gray = pp.to_gray(image)
    detector = (
        cv2.ORB_create(nfeatures=max_features)
        if method == "orb"
        else cv2.SIFT_create(nfeatures=max_features)
    )
    keypoints, descriptors = detector.detectAndCompute(gray, None)
    return tuple(keypoints), descriptors


def match_features(
    descriptors_a: np.ndarray | None,
    descriptors_b: np.ndarray | None,
    method: str = "orb",
    ratio: float = 0.75,
) -> list[cv2.DMatch]:
    """Brute-force 2-nearest-neighbour matching from ``a`` to ``b`` with Lowe's ratio test.

    A match is kept when its distance is below ``ratio`` times the second-best distance,
    i.e. when it is clearly better than the alternative (rejects repeated structures).
    """
    _check_method(method)
    if not 0 < ratio <= 1:
        raise ValueError(f"ratio must be in (0, 1], got {ratio!r}")
    if descriptors_a is None or descriptors_b is None or len(descriptors_b) < 2:
        return []
    matcher = cv2.BFMatcher(_NORMS[method])
    good = []
    for pair in matcher.knnMatch(descriptors_a, descriptors_b, k=2):
        if len(pair) == 2 and pair[0].distance < ratio * pair[1].distance:
            good.append(pair[0])
    return good


def estimate_homography(
    keypoints_a: tuple[cv2.KeyPoint, ...],
    keypoints_b: tuple[cv2.KeyPoint, ...],
    matches: list[cv2.DMatch],
    ransac_threshold: float = 3.0,
) -> tuple[np.ndarray, np.ndarray]:
    """RANSAC homography mapping ``a`` points to ``b`` points, and the boolean inlier mask.

    ``ransac_threshold`` is the maximum reprojection distance (px) of an inlier. Raises
    ``ValueError`` when fewer than 4 matches are given or no homography is found.
    """
    if ransac_threshold <= 0:
        raise ValueError(f"ransac_threshold must be > 0, got {ransac_threshold!r}")
    if len(matches) < 4:
        raise ValueError(f"need at least 4 matches for a homography, got {len(matches)}")
    src = np.float32([keypoints_a[m.queryIdx].pt for m in matches])
    dst = np.float32([keypoints_b[m.trainIdx].pt for m in matches])
    homography, mask = cv2.findHomography(src, dst, cv2.RANSAC, ransac_threshold)
    if homography is None:
        raise ValueError("RANSAC found no homography")
    return homography, mask.ravel().astype(bool)


def align(
    image: np.ndarray,
    reference: np.ndarray,
    method: str = "sift",
    max_features: int = 2000,
    ratio: float = 0.75,
    ransac_threshold: float = 3.0,
    min_inliers: int = 10,
) -> Registration:
    """Register ``image`` to ``reference`` and warp it into the reference frame.

    SIFT is the default: on synthetic boards it was about 4x more accurate than ORB and never
    failed, at about twice the time (see the algorithm doc). ORB stays available for speed.

    Raises ``ValueError`` when fewer than ``min_inliers`` matches support the homography:
    a homography from very few points is usually wrong, and a wrong alignment is worse than
    none for later comparison.
    """
    pp._check_image(reference)
    kp_img, des_img = detect_features(image, method, max_features)
    kp_ref, des_ref = detect_features(reference, method, max_features)
    matches = match_features(des_img, des_ref, method, ratio)
    homography, inliers = estimate_homography(kp_img, kp_ref, matches, ransac_threshold)
    n_inliers = int(inliers.sum())
    if n_inliers < min_inliers:
        raise ValueError(f"only {n_inliers} inliers (< {min_inliers}); registration unreliable")
    h, w = reference.shape[:2]
    aligned = cv2.warpPerspective(image, homography, (w, h), flags=cv2.INTER_LINEAR)
    return Registration(homography, aligned, (len(kp_img), len(kp_ref)), len(matches), n_inliers)


def corner_error(estimated: np.ndarray, truth: np.ndarray, size: tuple[int, int]) -> float:
    """Mean distance (px) between the four image corners mapped by two homographies.

    ``size`` is (height, width) of the image the homographies are applied to.
    """
    h, w = size
    corners = np.float64([[0, 0], [w - 1, 0], [w - 1, h - 1], [0, h - 1]]).reshape(-1, 1, 2)
    a = cv2.perspectiveTransform(corners, np.asarray(estimated, np.float64))
    b = cv2.perspectiveTransform(corners, np.asarray(truth, np.float64))
    return float(np.linalg.norm(a - b, axis=2).mean())
