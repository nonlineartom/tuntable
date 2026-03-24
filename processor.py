"""Resize and optimize extracted frames."""

from PIL import Image


def process_frames(frame_paths, target_width, progress_callback=None):
    """Resize frames to target_width maintaining aspect ratio.

    Returns list of PIL Image objects.
    """
    if progress_callback:
        progress_callback("Processing frames...")

    processed = []
    for i, path in enumerate(frame_paths):
        img = Image.open(path).convert("RGB")
        ratio = target_width / img.width
        target_height = round(img.height * ratio)
        # Ensure even dimensions
        target_height -= target_height % 2
        target_w = target_width - (target_width % 2)
        img = img.resize((target_w, target_height), Image.LANCZOS)
        processed.append(img)

    return processed
