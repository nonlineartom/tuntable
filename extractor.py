"""Extract evenly-spaced frames from a video using ffmpeg."""

import os
import subprocess
import tempfile
from utils import find_ffmpeg, probe_video


def extract_frames(video_path, frame_count, temp_dir=None, progress_callback=None,
                   start_frame=0, end_frame=None):
    """Extract `frame_count` evenly-spaced frames from a video.

    If start_frame and end_frame are provided, only extracts from that range.
    Returns a list of file paths to the extracted JPEG frames, sorted in order.
    """
    ffmpeg = find_ffmpeg()
    info = probe_video(video_path)
    total_frames = info["total_frames"]

    if temp_dir is None:
        temp_dir = tempfile.mkdtemp(prefix="relathed_")

    output_pattern = os.path.join(temp_dir, "frame_%04d.jpg")

    # Determine frame range and interval
    if end_frame is not None and end_frame > start_frame:
        range_frames = end_frame - start_frame
        if range_frames < frame_count:
            frame_count = range_frames
        interval = max(1, range_frames // frame_count)
        # Only select frames within the trimmed range, evenly spaced
        select_expr = (
            f"between(n\\,{start_frame}\\,{end_frame})"
            f"*not(mod(n-{start_frame}\\,{interval}))"
        )
    else:
        if total_frames < frame_count:
            frame_count = total_frames
        interval = max(1, total_frames // frame_count)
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
        if end_frame is not None:
            progress_callback("Extracting frames from trimmed range...")
        else:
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
