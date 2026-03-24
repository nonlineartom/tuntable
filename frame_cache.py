"""Extract individual frames or thumbnail strips from video via ffmpeg."""

import os
import subprocess
import tempfile

from PIL import Image
from utils import find_ffmpeg, probe_video
import config


def extract_thumbnail_strip(video_path, count=150, width=None):
    """Extract evenly-spaced low-res thumbnails for fast scrubbing.

    Returns (list_of_PIL_images, list_of_frame_numbers).
    """
    if width is None:
        width = config.TRIM_THUMBNAIL_WIDTH

    ffmpeg = find_ffmpeg()
    info = probe_video(video_path)
    total_frames = info["total_frames"]

    if count > total_frames:
        count = total_frames

    interval = max(1, total_frames // count)

    temp_dir = tempfile.mkdtemp(prefix="relathed_thumbs_")
    output_pattern = os.path.join(temp_dir, "thumb_%04d.jpg")

    select_expr = f"not(mod(n\\,{interval}))"
    cmd = [
        ffmpeg, "-y",
        "-i", str(video_path),
        "-vf", f"select='{select_expr}',scale={width}:-1",
        "-vsync", "vfr",
        "-frames:v", str(count),
        "-q:v", "4",
        output_pattern,
    ]

    result = subprocess.run(
        cmd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
        stderr=subprocess.PIPE, text=True,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )

    if result.returncode != 0:
        raise RuntimeError(f"ffmpeg thumbnail extraction failed: {result.stderr[:500]}")

    # Load thumbnails into PIL images
    thumb_files = sorted(
        f for f in os.listdir(temp_dir) if f.startswith("thumb_") and f.endswith(".jpg")
    )

    images = []
    frame_numbers = []
    for i, fname in enumerate(thumb_files):
        img = Image.open(os.path.join(temp_dir, fname)).copy()
        images.append(img)
        frame_numbers.append(i * interval)

    # Cleanup temp dir
    import shutil
    shutil.rmtree(temp_dir, ignore_errors=True)

    return images, frame_numbers


def extract_single_frame(video_path, frame_number, fps, width=None):
    """Extract a single frame at a specific position.

    Returns a PIL Image.
    """
    if width is None:
        width = config.TRIM_DISPLAY_WIDTH

    ffmpeg = find_ffmpeg()
    timestamp = frame_number / fps

    temp_dir = tempfile.mkdtemp(prefix="relathed_frame_")
    output_path = os.path.join(temp_dir, "frame.jpg")

    cmd = [
        ffmpeg, "-y",
        "-ss", f"{timestamp:.4f}",
        "-i", str(video_path),
        "-vframes", "1",
        "-vf", f"scale={width}:-1",
        "-q:v", "2",
        output_path,
    ]

    result = subprocess.run(
        cmd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
        stderr=subprocess.PIPE, text=True,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )

    if result.returncode != 0:
        raise RuntimeError(f"ffmpeg frame extraction failed: {result.stderr[:500]}")

    img = Image.open(output_path).copy()

    import shutil
    shutil.rmtree(temp_dir, ignore_errors=True)

    return img
