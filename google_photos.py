"""Download video from a Google Photos shared link.

Google Photos shared links (photos.app.goo.gl or photos.google.com/share)
contain video download URLs in the page HTML. This module extracts and
downloads the video to a local file.
"""

import os
import re
import tempfile
import urllib.request
import urllib.error


def is_google_photos_url(url):
    """Check if a URL is a Google Photos shared link."""
    if not url:
        return False
    return (
        "photos.app.goo.gl/" in url
        or "photos.google.com/share/" in url
        or "photos.google.com/photo/" in url
    )


def download_google_photos_video(url, output_dir=None, progress_callback=None):
    """Download video from a Google Photos shared link.

    Fetches the shared page HTML, extracts the direct video URL from
    Google's video-downloads CDN, and downloads it locally.

    Args:
        url: Google Photos shared link (photos.app.goo.gl/... or photos.google.com/share/...)
        output_dir: Directory to save the video. Uses temp dir if None.
        progress_callback: Optional callable(message, percent).

    Returns:
        Path to the downloaded video file.

    Raises:
        RuntimeError: If the video URL cannot be found or download fails.
    """
    if output_dir is None:
        output_dir = tempfile.mkdtemp(prefix="relathed_gphoto_")

    if progress_callback:
        progress_callback("Fetching Google Photos page...", 5)

    # Follow redirects and fetch page HTML
    try:
        req = urllib.request.Request(url, headers={
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                          "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        })
        with urllib.request.urlopen(req, timeout=30) as response:
            html = response.read().decode("utf-8", errors="replace")
    except urllib.error.URLError as e:
        raise RuntimeError(f"Could not fetch Google Photos page: {e}")

    if progress_callback:
        progress_callback("Searching for video URL...", 15)

    # Look for video download URLs in the page source
    # Google Photos embeds video URLs in various patterns
    video_url = None

    # Pattern 1: Direct video-downloads URL
    patterns = [
        r'(https://video-downloads\.googleusercontent\.com/[^"\'\\]+)',
        r'(https://lh3\.googleusercontent\.com/[^"\'\\]*?=m\d+)',
        r'(https://[a-z0-9\-]+\.googleusercontent\.com/[^"\'\\]*?(?:video|mp4|mov)[^"\'\\]*)',
    ]

    for pattern in patterns:
        matches = re.findall(pattern, html)
        if matches:
            # Take the longest match (most complete URL)
            video_url = max(matches, key=len)
            # Unescape any escaped characters
            video_url = video_url.replace("\\u003d", "=").replace("\\u0026", "&")
            video_url = video_url.replace("\\x3d", "=").replace("\\x26", "&")
            break

    # Pattern 2: Look in encoded data arrays for video URLs
    if not video_url:
        # Google Photos often stores media URLs in JavaScript data arrays
        url_patterns = re.findall(
            r'https://[a-z0-9\-]+\.googleusercontent\.com/[A-Za-z0-9_\-/=.]+',
            html
        )
        for candidate in url_patterns:
            candidate = candidate.replace("\\u003d", "=").replace("\\u0026", "&")
            # Video URLs typically contain specific patterns
            if any(hint in candidate for hint in ["=m18", "=m22", "=m37", "=m18", "=dv"]):
                video_url = candidate
                break

    # Pattern 3: Try appending video download suffix to image URLs
    if not video_url:
        image_urls = re.findall(
            r'(https://lh3\.googleusercontent\.com/pw/[A-Za-z0-9_\-/=.]+)',
            html
        )
        if image_urls:
            # Use the first image URL and modify it for video download
            base_url = image_urls[0].split("=")[0]
            video_url = base_url + "=dv"

    if not video_url:
        raise RuntimeError(
            "Could not find video URL in Google Photos page. "
            "The link may not contain a video, or Google's page format may have changed.\n\n"
            "Workaround: Download the video manually from Google Photos and use the local file."
        )

    if progress_callback:
        progress_callback("Downloading video...", 25)

    # Download the video
    output_path = os.path.join(output_dir, "google_photos_video.mp4")

    try:
        req = urllib.request.Request(video_url, headers={
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                          "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        })
        with urllib.request.urlopen(req, timeout=120) as response:
            total_size = response.headers.get("Content-Length")
            total_size = int(total_size) if total_size else None

            downloaded = 0
            chunk_size = 1024 * 1024  # 1MB chunks

            with open(output_path, "wb") as f:
                while True:
                    chunk = response.read(chunk_size)
                    if not chunk:
                        break
                    f.write(chunk)
                    downloaded += len(chunk)

                    if progress_callback and total_size:
                        pct = 25 + int(70 * downloaded / total_size)
                        size_mb = downloaded / (1024 * 1024)
                        total_mb = total_size / (1024 * 1024)
                        progress_callback(
                            f"Downloading video... {size_mb:.1f}/{total_mb:.1f} MB",
                            min(pct, 95),
                        )

    except urllib.error.URLError as e:
        raise RuntimeError(f"Failed to download video: {e}")

    if not os.path.exists(output_path) or os.path.getsize(output_path) == 0:
        raise RuntimeError("Downloaded file is empty. The URL may have expired.")

    if progress_callback:
        size_mb = os.path.getsize(output_path) / (1024 * 1024)
        progress_callback(f"Video downloaded ({size_mb:.1f} MB)", 100)

    return output_path
