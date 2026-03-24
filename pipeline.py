"""Orchestrate the full video-to-viewer pipeline."""

import os
import shutil
import tempfile

from extractor import extract_frames
from processor import process_frames, process_preview_frame
from spritesheet import create_sprite_sheet
from codegen import generate_snippet
from stabilizer import stabilize_frames, is_stabilization_available
import config


def run_preview(video_path, frame_count, frame_width, bg_method,
                bg_color=None, bg_tolerance=config.DEFAULT_BG_TOLERANCE,
                start_frame=0, end_frame=None,
                progress_callback=None):
    """Extract 3 sample frames and process them with background removal.

    Returns list of (original_rgb, processed_rgba) PIL Image tuples.
    """
    temp_dir = tempfile.mkdtemp(prefix="relathed_preview_")
    try:
        if progress_callback:
            progress_callback("Extracting sample frames...", 10)

        frame_paths = extract_frames(
            video_path, frame_count, temp_dir, progress_callback,
            start_frame=start_frame, end_frame=end_frame,
        )
        total = len(frame_paths)
        indices = [0, total // 2, total - 1]
        sample_paths = [frame_paths[i] for i in indices if i < total]

        results = []
        for i, path in enumerate(sample_paths):
            if progress_callback:
                progress_callback(f"Processing sample frame {i + 1}/{len(sample_paths)}...", 30 + i * 25)
            original, processed = process_preview_frame(
                path, frame_width, bg_method, bg_color, bg_tolerance
            )
            results.append((original, processed))

        if progress_callback:
            progress_callback("Preview ready", 100)

        return results
    finally:
        shutil.rmtree(temp_dir, ignore_errors=True)


def run_pipeline(
    video_path,
    output_dir,
    frame_count=config.DEFAULT_FRAME_COUNT,
    frame_width=config.DEFAULT_FRAME_WIDTH,
    quality=config.DEFAULT_QUALITY,
    fmt=config.DEFAULT_FORMAT,
    interaction_mode=config.DEFAULT_MODE,
    bg_method=config.BG_REMOVE_NONE,
    bg_color=None,
    bg_tolerance=config.DEFAULT_BG_TOLERANCE,
    start_frame=0,
    end_frame=None,
    stabilize=config.STABILIZE_DEFAULT,
    progress_callback=None,
):
    """Run the full pipeline: extract -> stabilize -> process -> sprite sheet -> code snippet.

    Returns dict with output file paths and metadata.
    """
    if bg_method != config.BG_REMOVE_NONE:
        fmt = config.FORMAT_PNG

    has_bg = bg_method != config.BG_REMOVE_NONE
    has_trim = end_frame is not None and end_frame > start_frame
    has_stab = stabilize and is_stabilization_available()
    total_steps = 6 if has_stab else 5

    os.makedirs(output_dir, exist_ok=True)
    temp_dir = tempfile.mkdtemp(prefix="relathed_")

    try:
        # Step 1: Extract frames
        if progress_callback:
            trim_note = " (trimmed range)" if has_trim else ""
            progress_callback(f"Extracting frames{trim_note}... (step 1/{total_steps})", 5)

        frame_paths = extract_frames(
            video_path, frame_count, temp_dir, progress_callback,
            start_frame=start_frame, end_frame=end_frame,
        )
        actual_count = len(frame_paths)

        if progress_callback:
            progress_callback(f"Extracted {actual_count} frames", 18)

        # Step 1.5: Stabilize frames (if no tripod was used)
        if has_stab:
            if progress_callback:
                progress_callback(f"Stabilizing frames (handheld correction)... (step 2/{total_steps})", 20)
            stabilize_frames(frame_paths, progress_callback=progress_callback)
            if progress_callback:
                progress_callback("Frames stabilized", 35)

        # Step 2: Process frames (resize + optional bg removal)
        if has_bg:
            if progress_callback:
                method_name = "AI" if bg_method == config.BG_REMOVE_AI else "color threshold"
                progress_callback(
                    f"Removing backgrounds ({method_name})... (step 2/{total_steps})", 25
                )
        else:
            if progress_callback:
                progress_callback(f"Resizing frames... (step 2/{total_steps})", 25)

        frames = process_frames(
            frame_paths, frame_width,
            bg_method=bg_method, bg_color=bg_color, bg_tolerance=bg_tolerance,
            progress_callback=progress_callback,
        )

        if progress_callback:
            progress_callback("Frames processed", 60 if has_bg else 50)

        # Step 3: Build sprite sheet
        if fmt == "JPEG":
            ext = ".jpg"
        elif fmt == "WebP":
            ext = ".webp"
        else:
            ext = ".png"
        sheet_path = os.path.join(output_dir, "sprite_sheet" + ext)

        if progress_callback:
            progress_callback(f"Building sprite sheet... (step 3/{total_steps})", 65)

        sheet_path, columns, rows, fw, fh = create_sprite_sheet(
            frames, sheet_path, fmt, quality, progress_callback
        )

        if progress_callback:
            progress_callback("Sprite sheet created", 80)

        # Step 4: Generate code snippet
        if progress_callback:
            progress_callback(f"Generating viewer code... (step 4/{total_steps})", 85)

        snippet_path = os.path.join(output_dir, "viewer.html")
        generate_snippet(
            snippet_path, actual_count, columns, rows, fw, fh,
            interaction_mode, config.SPRITE_URL_PLACEHOLDER, progress_callback
        )

        # Step 5: Write deployment instructions
        if progress_callback:
            progress_callback(f"Writing deployment guide... (step 5/{total_steps})", 92)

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
        shutil.rmtree(temp_dir, ignore_errors=True)


def write_readme(path, sheet_path, snippet_path, cols, rows, fw, fh, count, size_mb):
    """Write deployment instructions."""
    sheet_name = os.path.basename(sheet_path)
    with open(path, "w", encoding="utf-8") as f:
        f.write(f"""RELATHED \u2014 a second turn
360\u00b0 Product Viewer Deployment Guide
================================================

Your files:
  - {sheet_name}  ({size_mb:.1f} MB) \u2014 the sprite sheet image
  - viewer.html \u2014 the code to paste into Squarespace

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
   - Add a "Code Block" where you want the 360\u00b0 viewer
   - Paste the entire contents of viewer.html into the code block
   - Make sure "Display Source" is UNCHECKED
   - Save and publish

4. TEST
   - Preview your page
   - You should see the product image
   - Click and drag (or hover) to rotate the product
   - Test on mobile too \u2014 touch drag should work

TROUBLESHOOTING:
  - Image not showing? Check that the URL is correct and accessible
  - Viewer too wide/narrow? Adjust the max-width in the first line of the code
  - Rotation feels too fast/slow? Change the "sensitivity" value in the script
    (higher = slower, lower = faster)
""")
