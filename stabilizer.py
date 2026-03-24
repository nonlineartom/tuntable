"""Frame stabilization using OpenCV feature matching.

Aligns extracted frames to compensate for camera shake (XY translation)
when the video was filmed without a tripod. Uses ORB feature detection
and affine transformation to register each frame against a reference.
"""

import numpy as np
from PIL import Image

try:
    import cv2
    _HAS_OPENCV = True
except ImportError:
    _HAS_OPENCV = False


def is_stabilization_available():
    """Check if OpenCV is available for stabilization."""
    return _HAS_OPENCV


def stabilize_frames(frame_paths, progress_callback=None):
    """Stabilize a sequence of frames by aligning them to the first frame.

    Uses ORB feature matching to detect XY translation/rotation between frames,
    then applies an affine warp to each frame so the product stays fixed in place.

    Args:
        frame_paths: List of file paths to extracted JPEG frames.
        progress_callback: Optional callable(message).

    Returns:
        List of file paths (same paths, frames overwritten with stabilized versions).
    """
    if not _HAS_OPENCV:
        raise RuntimeError("OpenCV is required for stabilization. Install with: pip install opencv-python-headless")

    if len(frame_paths) < 2:
        return frame_paths

    # Load reference frame (first frame)
    ref_img = cv2.imread(frame_paths[0])
    if ref_img is None:
        return frame_paths

    ref_grey = cv2.cvtColor(ref_img, cv2.COLOR_BGR2GRAY)
    h, w = ref_grey.shape

    # Initialize ORB detector
    orb = cv2.ORB_create(nfeatures=500)
    ref_kp, ref_desc = orb.detectAndCompute(ref_grey, None)

    if ref_desc is None:
        # No features found in reference frame
        return frame_paths

    # Brute-force matcher with Hamming distance (for ORB binary descriptors)
    bf = cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=False)

    total = len(frame_paths)
    for i in range(1, total):
        if progress_callback:
            progress_callback(f"Stabilizing frame {i + 1}/{total}...")

        try:
            img = cv2.imread(frame_paths[i])
            if img is None:
                continue

            grey = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
            kp, desc = orb.detectAndCompute(grey, None)

            if desc is None or len(kp) < 4:
                continue

            # Match features
            matches = bf.knnMatch(ref_desc, desc, k=2)

            # Lowe's ratio test to filter good matches
            good_matches = []
            for match_pair in matches:
                if len(match_pair) == 2:
                    m, n = match_pair
                    if m.distance < 0.75 * n.distance:
                        good_matches.append(m)

            if len(good_matches) < 6:
                continue

            # Extract matched point coordinates
            src_pts = np.float32([ref_kp[m.queryIdx].pt for m in good_matches]).reshape(-1, 1, 2)
            dst_pts = np.float32([kp[m.trainIdx].pt for m in good_matches]).reshape(-1, 1, 2)

            # Estimate rigid transformation (translation + rotation only, no scale)
            transform, inliers = cv2.estimateAffinePartial2D(
                dst_pts, src_pts, method=cv2.RANSAC, ransacReprojThreshold=3.0
            )

            if transform is None:
                continue

            # Apply the transformation to align this frame to the reference
            stabilized = cv2.warpAffine(
                img, transform, (w, h),
                flags=cv2.INTER_LINEAR,
                borderMode=cv2.BORDER_REFLECT_101,
            )

            # Overwrite the frame file
            cv2.imwrite(frame_paths[i], stabilized, [cv2.IMWRITE_JPEG_QUALITY, 95])

        except Exception:
            # If any frame fails, skip it silently
            continue

    return frame_paths
