"""Utility functions for ffmpeg detection and path resolution."""

import shutil
import subprocess
import json


def find_ffmpeg():
    """Find ffmpeg binary. Tries static-ffmpeg package first, then system PATH."""
    # Try static-ffmpeg package
    try:
        import static_ffmpeg
        static_ffmpeg.add_paths()
    except ImportError:
        pass

    # Check system PATH
    path = shutil.which("ffmpeg")
    if path:
        return path

    raise FileNotFoundError(
        "ffmpeg not found. Install it from https://ffmpeg.org/download.html "
        "or run: pip install static-ffmpeg"
    )


def find_ffprobe():
    """Find ffprobe binary."""
    try:
        import static_ffmpeg
        static_ffmpeg.add_paths()
    except ImportError:
        pass

    path = shutil.which("ffprobe")
    if path:
        return path

    raise FileNotFoundError(
        "ffprobe not found. Install it from https://ffmpeg.org/download.html "
        "or run: pip install static-ffmpeg"
    )


def probe_video(video_path):
    """Get video metadata using ffprobe. Returns dict with duration, fps, width, height, total_frames."""
    ffprobe = find_ffprobe()
    cmd = [
        ffprobe, "-v", "quiet",
        "-print_format", "json",
        "-show_streams", "-show_format",
        str(video_path)
    ]
    result = subprocess.run(
        cmd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
        stderr=subprocess.PIPE, text=True, check=True,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )
    data = json.loads(result.stdout)

    video_stream = None
    for stream in data.get("streams", []):
        if stream.get("codec_type") == "video":
            video_stream = stream
            break

    if not video_stream:
        raise ValueError("No video stream found in file")

    # Parse fps from r_frame_rate (e.g. "25/1" or "30000/1001")
    r_frame_rate = video_stream.get("r_frame_rate", "25/1")
    num, den = map(int, r_frame_rate.split("/"))
    fps = num / den if den else 25.0

    duration = float(data.get("format", {}).get("duration", 0))
    if duration == 0:
        duration = float(video_stream.get("duration", 0))

    width = int(video_stream.get("width", 1920))
    height = int(video_stream.get("height", 1080))

    # Try to get frame count from stream, fallback to duration * fps
    nb_frames = video_stream.get("nb_frames")
    if nb_frames and nb_frames != "N/A":
        total_frames = int(nb_frames)
    else:
        total_frames = int(duration * fps)

    return {
        "duration": duration,
        "fps": fps,
        "width": width,
        "height": height,
        "total_frames": total_frames,
    }
