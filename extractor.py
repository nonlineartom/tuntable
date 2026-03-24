"""Extract evenly-spaced frames from a video using ffmpeg."""

import os
import subprocess
import tempfile
from utils import find_ffmpeg, probe_video


def extract_frames(video_path, frame_count, temp_dir=None, progress_callback=None):
    """Extract `frame_count` evenly-spaced frames from a video.

    Returns a list of file paths to the extracted JPEG frames, sorted in order.
    """
    ffmpeg = find_ffmpeg()
    info = probe_video(video_path)
    total_frames = info["total_frames"]

    if total_frames < frame_count:
        frame_count = total_frames

    interval = max(1, total_frames // frame_count)

    if temp_dir is None:
        temp_dir = tempfile.mkdtemp(prefix="tuntable_")

    output_pattern = os.path.join(temp_dir, "frame_%04d.jpg")

    # Single-pass extraction using the select filter
    select_expr = f"not(mod(n\\,{interval}))"
    cmd = [
        ffmpeg, "-y",
        "-i", str(video_path),
        "-vf", f"select='{select_expr}',scale=-1:-1",
        "-vsync", "vfr",
        "-frames:v", str(frame_count),
        "-q:v", "2",
        output_pattern,
    ]

    if progress_callback:
        progress_callback("Extracting frames...")

    result = subprocess.run(
        cmd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
        stderr=subprocess.PIPE, text=True,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )

    if result.returncode != 0:
        raise RuntimeError(f"ffmpeg extraction failed: {result.stderr[:500]}")

    # Collect extracted frame paths in order
    frames = sorted(
        os.path.join(temp_dir, f)
        for f in os.listdir(temp_dir)
        if f.startswith("frame_") and f.endswith(".jpg")
    )

    if not frames:
        raise RuntimeError("No frames were extracted. Is the video file valid?")

    return frames
