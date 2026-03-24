"""Generate the Squarespace HTML/JS/CSS code snippet from the viewer template."""

import os

import config


def get_template_path():
    """Resolve template path, works both in dev and PyInstaller bundle."""
    # PyInstaller sets _MEIPASS for bundled apps
    base = getattr(__import__("sys"), "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, "templates", "viewer.html")


def generate_snippet(
    output_path,
    frame_count,
    columns,
    rows,
    frame_width,
    frame_height,
    interaction_mode=config.DEFAULT_MODE,
    sprite_url=config.SPRITE_URL_PLACEHOLDER,
    progress_callback=None,
):
    """Read the viewer template, substitute placeholders, write the output file."""
    if progress_callback:
        progress_callback("Generating code snippet...")

    template_path = get_template_path()
    with open(template_path, "r", encoding="utf-8") as f:
        html = f.read()

    aspect_ratio = round((frame_height / frame_width) * 100, 2)

    replacements = {
        "{{FRAME_COUNT}}": str(frame_count),
        "{{COLUMNS}}": str(columns),
        "{{ROWS}}": str(rows),
        "{{FRAME_WIDTH}}": str(frame_width),
        "{{FRAME_HEIGHT}}": str(frame_height),
        "{{ASPECT_RATIO}}": str(aspect_ratio),
        "{{INTERACTION_MODE}}": interaction_mode,
        "{{SPRITE_URL}}": sprite_url,
    }

    for placeholder, value in replacements.items():
        html = html.replace(placeholder, value)

    with open(output_path, "w", encoding="utf-8") as f:
        f.write(html)

    return output_path
