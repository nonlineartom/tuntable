"""Orchestrate the full video-to-viewer pipeline."""

import os
import shutil
import tempfile

from extractor import extract_frames
from processor import process_frames
from spritesheet import create_sprite_sheet
from codegen import generate_snippet
import config


def run_pipeline(
    video_path,
    output_dir,
    frame_count=config.DEFAULT_FRAME_COUNT,
    frame_width=config.DEFAULT_FRAME_WIDTH,
    quality=config.DEFAULT_QUALITY,
    fmt=config.DEFAULT_FORMAT,
    interaction_mode=config.DEFAULT_MODE,
    progress_callback=None,
):
    """Run the full pipeline: extract → process → sprite sheet → code snippet.

    Returns dict with output file paths and metadata.
    """
    os.makedirs(output_dir, exist_ok=True)
    temp_dir = tempfile.mkdtemp(prefix="tuntable_")

    try:
        # 1. Extract frames
        if progress_callback:
            progress_callback("Extracting frames...", 5)
        frame_paths = extract_frames(video_path, frame_count, temp_dir, progress_callback)
        actual_count = len(frame_paths)

        if progress_callback:
            progress_callback(f"Extracted {actual_count} frames", 30)

        # 2. Process frames
        if progress_callback:
            progress_callback("Resizing frames...", 35)
        frames = process_frames(frame_paths, frame_width, progress_callback)

        if progress_callback:
            progress_callback("Frames processed", 55)

        # 3. Build sprite sheet
        ext = ".jpg" if fmt == "JPEG" else ".webp"
        sheet_path = os.path.join(output_dir, "sprite_sheet" + ext)
        sheet_path, columns, rows, fw, fh = create_sprite_sheet(
            frames, sheet_path, fmt, quality, progress_callback
        )

        if progress_callback:
            progress_callback("Sprite sheet created", 80)

        # 4. Generate code snippet
        snippet_path = os.path.join(output_dir, "viewer.html")
        generate_snippet(
            snippet_path, actual_count, columns, rows, fw, fh,
            interaction_mode, config.SPRITE_URL_PLACEHOLDER, progress_callback
        )

        # 5. Write deployment instructions
        readme_path = os.path.join(output_dir, "README.txt")
        sheet_size_mb = os.path.getsize(sheet_path) / (1024 * 1024)
        write_readme(readme_path, sheet_path, snippet_path, columns, rows, fw, fh, actual_count, sheet_size_mb)

        if progress_callback:
            progress_callback("Done!", 100)

        return {
            "sprite_sheet": sheet_path,
            "viewer_html": snippet_path,
            "readme": readme_path,
            "frame_count": actual_count,
            "columns": columns,
            "rows": rows,
            "frame_size": (fw, fh),
            "sheet_size_mb": round(sheet_size_mb, 2),
        }

    finally:
        # Clean up temp frames
        shutil.rmtree(temp_dir, ignore_errors=True)


def write_readme(path, sheet_path, snippet_path, cols, rows, fw, fh, count, size_mb):
    """Write deployment instructions."""
    sheet_name = os.path.basename(sheet_path)
    with open(path, "w", encoding="utf-8") as f:
        f.write(f"""TUNTABLE - 360° Product Viewer Deployment Guide
================================================

Your files:
  - {sheet_name}  ({size_mb:.1f} MB) — the sprite sheet image
  - viewer.html — the code to paste into Squarespace

Sprite sheet info:
  - {count} frames in a {cols}x{rows} grid
  - Each frame: {fw}x{fh} pixels

STEP-BY-STEP DEPLOYMENT TO SQUARESPACE:

1. UPLOAD THE SPRITE SHEET
   - Log into your Squarespace site
   - Go to any page, add an Image Block temporarily
   - Upload "{sheet_name}" via the image block
   - Right-click the uploaded image > "Copy Image Address" to get the URL
   - You can delete the temporary image block afterward

   Alternative: Upload via Design > Custom CSS > Manage Custom Files

2. EDIT THE CODE SNIPPET
   - Open "viewer.html" in a text editor
   - Find: PASTE_YOUR_IMAGE_URL_HERE
   - Replace it with the URL you copied in step 1

3. ADD TO YOUR PRODUCT PAGE
   - Edit your product page in Squarespace
   - Add a "Code Block" where you want the 360° viewer
   - Paste the entire contents of viewer.html into the code block
   - Make sure "Display Source" is UNCHECKED
   - Save and publish

4. TEST
   - Preview your page
   - You should see the product image
   - Click and drag (or hover) to rotate the product
   - Test on mobile too — touch drag should work

TROUBLESHOOTING:
  - Image not showing? Check that the URL is correct and accessible
  - Viewer too wide/narrow? Adjust the max-width in the first line of the code
  - Rotation feels too fast/slow? Change the "sensitivity" value in the script
    (higher = slower, lower = faster)
""")
