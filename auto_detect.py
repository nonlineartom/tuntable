"""SSIM-based auto-detection of 360-degree rotation loop point."""

import numpy as np
from PIL import Image

from frame_cache import extract_single_frame
import config

try:
    from skimage.metrics import structural_similarity as ssim
    _HAS_SKIMAGE = True
except ImportError:
    _HAS_SKIMAGE = False


def is_ssim_available():
    """Check if scikit-image SSIM is available."""
    return _HAS_SKIMAGE


def detect_360_endpoint(video_path, start_frame, fps, total_frames, progress_callback=None):
    """Find the frame where the product completes a full 360-degree rotation.

    Uses structural similarity (SSIM) to compare candidate frames against the
    start frame. The frame with the highest SSIM score (after at least 60% of
    the video) is the most likely 360-degree completion point.

    Args:
        video_path: Path to the video file.
        start_frame: The frame number marking the start of rotation.
        fps: Video frames per second.
        total_frames: Total frames in the video.
        progress_callback: Optional callable(message, percent).

    Returns:
        (best_frame_number, ssim_score) or None if no good match found.
    """
    if not _HAS_SKIMAGE:
        raise RuntimeError("scikit-image is required for auto-detection. Install with: pip install scikit-image")

    compare_width = 256  # Small size for fast SSIM comparison
    min_ssim = 0.7  # Minimum similarity threshold

    # Extract and prepare the start/reference frame
    if progress_callback:
        progress_callback("Extracting reference frame...", 5)

    ref_img = extract_single_frame(video_path, start_frame, fps, width=compare_width)
    ref_grey = np.array(ref_img.convert("L"))

    # Coarse search: scan from 60% to end of video with ~50 candidates
    search_start = int(total_frames * config.TRIM_AUTO_SEARCH_START)
    search_start = max(search_start, start_frame + config.TRIM_AUTO_SSIM_MIN_FRAMES)
    search_end = total_frames - 1

    if search_start >= search_end:
        return None

    num_candidates = 50
    candidate_frames = np.linspace(search_start, search_end, num_candidates, dtype=int)

    if progress_callback:
        progress_callback("Scanning for 360\u00b0 match (coarse pass)...", 10)

    best_frame = None
    best_score = -1.0
    scores = []

    for i, frame_num in enumerate(candidate_frames):
        try:
            candidate_img = extract_single_frame(video_path, int(frame_num), fps, width=compare_width)
            candidate_grey = np.array(candidate_img.convert("L"))

            # Ensure same dimensions
            if candidate_grey.shape != ref_grey.shape:
                candidate_img_resized = candidate_img.resize(ref_img.size, Image.LANCZOS).convert("L")
                candidate_grey = np.array(candidate_img_resized)

            score = ssim(ref_grey, candidate_grey)
            scores.append((int(frame_num), score))

            if score > best_score:
                best_score = score
                best_frame = int(frame_num)

        except Exception:
            continue

        if progress_callback:
            pct = 10 + int(60 * (i + 1) / num_candidates)
            progress_callback(f"Scanning for 360\u00b0 match... {i + 1}/{num_candidates}", pct)

    if best_score < min_ssim:
        if progress_callback:
            progress_callback("No confident match found", 100)
        return None

    # Refine: narrow window around the peak
    if progress_callback:
        progress_callback("Refining match (fine pass)...", 75)

    # Search ±2% of total frames around the best candidate
    refine_range = max(10, int(total_frames * 0.02))
    refine_start = max(search_start, best_frame - refine_range)
    refine_end = min(search_end, best_frame + refine_range)
    refine_candidates = np.linspace(refine_start, refine_end, 20, dtype=int)

    for i, frame_num in enumerate(refine_candidates):
        try:
            candidate_img = extract_single_frame(video_path, int(frame_num), fps, width=compare_width)
            candidate_grey = np.array(candidate_img.convert("L"))

            if candidate_grey.shape != ref_grey.shape:
                candidate_img_resized = candidate_img.resize(ref_img.size, Image.LANCZOS).convert("L")
                candidate_grey = np.array(candidate_img_resized)

            score = ssim(ref_grey, candidate_grey)

            if score > best_score:
                best_score = score
                best_frame = int(frame_num)

        except Exception:
            continue

        if progress_callback:
            pct = 75 + int(20 * (i + 1) / 20)
            progress_callback(f"Refining... {i + 1}/20", pct)

    if progress_callback:
        progress_callback(f"Match found (confidence: {best_score:.1%})", 100)

    return (best_frame, best_score)
