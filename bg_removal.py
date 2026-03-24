"""Background removal using AI (rembg) or color thresholding (OpenCV)."""

import os
import numpy as np
from PIL import Image

# Lazy imports for optional dependencies
try:
    import rembg
    _HAS_REMBG = True
except ImportError:
    _HAS_REMBG = False

try:
    import cv2
    _HAS_OPENCV = True
except ImportError:
    _HAS_OPENCV = False


def is_rembg_available():
    """Check if rembg is installed."""
    return _HAS_REMBG


def is_opencv_available():
    """Check if OpenCV is installed."""
    return _HAS_OPENCV


def is_rembg_model_downloaded():
    """Check if the u2net model is already cached."""
    model_path = os.path.join(os.path.expanduser("~"), ".u2net", "u2net.onnx")
    return os.path.isfile(model_path)


def remove_background_ai(image):
    """Remove background using rembg (u2net neural network).

    Args:
        image: PIL Image (RGB).

    Returns:
        PIL Image (RGBA) with background removed.
    """
    if not _HAS_REMBG:
        raise RuntimeError("rembg is not installed. Install with: pip install rembg")
    return rembg.remove(image)


def remove_background_color(image, bg_color=None, tolerance=30):
    """Remove background using color distance thresholding.

    Args:
        image: PIL Image (RGB).
        bg_color: (R, G, B) tuple of background color. Auto-detected if None.
        tolerance: Color distance threshold (0-100). Higher = more aggressive removal.

    Returns:
        PIL Image (RGBA) with background removed.
    """
    if bg_color is None:
        bg_color = auto_detect_bg_color(image)

    img_array = np.array(image, dtype=np.float32)
    bg = np.array(bg_color, dtype=np.float32)

    # Euclidean distance from each pixel to the background color
    distance = np.sqrt(np.sum((img_array - bg) ** 2, axis=2))

    # Scale tolerance: 0-100 user range → 0-255 color distance
    threshold = tolerance * 2.55

    # Create alpha mask: 0 = background, 255 = foreground
    alpha = np.where(distance <= threshold, 0, 255).astype(np.uint8)

    if _HAS_OPENCV:
        # Morphological cleanup: remove noise, fill small holes
        kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
        alpha = cv2.morphologyEx(alpha, cv2.MORPH_CLOSE, kernel, iterations=2)
        alpha = cv2.morphologyEx(alpha, cv2.MORPH_OPEN, kernel, iterations=1)

        # Gaussian blur on edges for anti-aliasing
        alpha = cv2.GaussianBlur(alpha, (3, 3), 0)

    # Compose RGBA
    rgba = np.dstack([np.array(image), alpha])
    return Image.fromarray(rgba, "RGBA")


def auto_detect_bg_color(image):
    """Auto-detect the background color by sampling edge pixels.

    Samples the outermost rows and columns and returns the median color.

    Args:
        image: PIL Image (RGB).

    Returns:
        (R, G, B) tuple.
    """
    img_array = np.array(image)
    h, w = img_array.shape[:2]

    # Collect edge pixels: top row, bottom row, left col, right col
    edge_pixels = np.concatenate([
        img_array[0, :, :],          # top row
        img_array[h - 1, :, :],      # bottom row
        img_array[:, 0, :],          # left column
        img_array[:, w - 1, :],      # right column
    ], axis=0)

    # Median color (robust to outliers from product edges)
    median_color = np.median(edge_pixels, axis=0).astype(int)
    return tuple(median_color)
