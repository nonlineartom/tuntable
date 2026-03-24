"""Resize and optimize extracted frames, with optional background removal."""

from PIL import Image
from bg_removal import remove_background_ai, remove_background_color, auto_detect_bg_color
import config


def _resize_frame(path, target_width):
    """Open and resize a single frame, returning a PIL Image (RGB)."""
    img = Image.open(path).convert("RGB")
    ratio = target_width / img.width
    target_height = round(img.height * ratio)
    # Ensure even dimensions
    target_height -= target_height % 2
    target_w = target_width - (target_width % 2)
    return img.resize((target_w, target_height), Image.LANCZOS)


def _apply_bg_removal(img, bg_method, bg_color, bg_tolerance):
    """Apply background removal to a single PIL Image. Returns RGBA."""
    if bg_method == config.BG_REMOVE_AI:
        return remove_background_ai(img)
    elif bg_method == config.BG_REMOVE_COLOR:
        return remove_background_color(img, bg_color, bg_tolerance)
    return img


def process_frames(frame_paths, target_width, bg_method=config.BG_REMOVE_NONE,
                   bg_color=None, bg_tolerance=config.DEFAULT_BG_TOLERANCE,
                   progress_callback=None):
    """Resize frames to target_width, optionally removing backgrounds.

    Returns list of PIL Image objects (RGB if no bg removal, RGBA if bg removal).
    """
    total = len(frame_paths)
    has_bg_removal = bg_method != config.BG_REMOVE_NONE
    method_label = "AI" if bg_method == config.BG_REMOVE_AI else "color"

    processed = []
    for i, path in enumerate(frame_paths):
        img = _resize_frame(path, target_width)

        if has_bg_removal:
            if progress_callback:
                progress_callback(
                    f"Removing background ({method_label}) — frame {i + 1}/{total}..."
                )
            img = _apply_bg_removal(img, bg_method, bg_color, bg_tolerance)
        else:
            if progress_callback and i == 0:
                progress_callback("Resizing frames...")

        processed.append(img)

    return processed


def process_preview_frame(frame_path, target_width, bg_method, bg_color=None,
                          bg_tolerance=config.DEFAULT_BG_TOLERANCE):
    """Process a single frame for preview purposes.

    Returns (original_rgb, processed) where processed is RGBA if bg removal is on.
    """
    original = _resize_frame(frame_path, target_width)
    processed = _apply_bg_removal(original.copy(), bg_method, bg_color, bg_tolerance)
    return original, processed
