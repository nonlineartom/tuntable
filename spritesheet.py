"""Assemble frames into an optimized sprite sheet grid."""

import math
from PIL import Image


def optimal_columns(frame_count):
    """Find the column count that makes the grid closest to square."""
    sqrt_val = math.isqrt(frame_count)
    # Search outward from sqrt for a factor
    for offset in range(0, sqrt_val):
        for candidate in [sqrt_val - offset, sqrt_val + offset + 1]:
            if candidate > 0 and frame_count % candidate == 0:
                return candidate
    return frame_count  # fallback: single row


def create_sprite_sheet(frames, output_path, fmt="JPEG", quality=80, progress_callback=None):
    """Create a sprite sheet from a list of PIL Image objects.

    Returns (output_path, columns, rows, frame_width, frame_height).
    """
    if progress_callback:
        progress_callback("Building sprite sheet...")

    frame_count = len(frames)
    columns = optimal_columns(frame_count)
    rows = math.ceil(frame_count / columns)

    frame_w, frame_h = frames[0].size
    sheet_w = columns * frame_w
    sheet_h = rows * frame_h

    # Safety check for browser texture limits
    if sheet_w > 16384 or sheet_h > 16384:
        raise ValueError(
            f"Sprite sheet would be {sheet_w}x{sheet_h}px, exceeding the 16384px browser limit. "
            "Reduce frame count or frame width."
        )

    # Use RGBA canvas if frames have alpha (background removal)
    has_alpha = frames[0].mode == "RGBA"
    if has_alpha:
        sheet = Image.new("RGBA", (sheet_w, sheet_h), (0, 0, 0, 0))
    else:
        sheet = Image.new("RGB", (sheet_w, sheet_h), (255, 255, 255))

    for i, frame in enumerate(frames):
        col = i % columns
        row = i // columns
        pos = (col * frame_w, row * frame_h)
        if has_alpha:
            sheet.paste(frame, pos, frame)  # use alpha as mask
        else:
            sheet.paste(frame, pos)

    save_kwargs = {}
    if fmt == "JPEG":
        save_kwargs = {"quality": quality, "progressive": True, "optimize": True}
        if not output_path.lower().endswith((".jpg", ".jpeg")):
            output_path += ".jpg"
    elif fmt == "WebP":
        save_kwargs = {"quality": quality, "method": 4}
        if not output_path.lower().endswith(".webp"):
            output_path += ".webp"
    elif fmt == "PNG":
        save_kwargs = {"optimize": True}
        if not output_path.lower().endswith(".png"):
            output_path += ".png"

    sheet.save(output_path, fmt, **save_kwargs)

    return output_path, columns, rows, frame_w, frame_h
