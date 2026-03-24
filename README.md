# Relathed

***a second turn***

**Convert turntable product videos into interactive 360° viewers for Squarespace.**

Relathed is a desktop app that takes a video of a product rotating on a turntable and generates an interactive, drag-to-rotate viewer you can embed directly on your Squarespace product pages. It handles everything: trimming the exact 360° rotation, stabilizing handheld footage, removing backgrounds, and producing a ready-to-deploy sprite sheet with viewer code.

## Features

- **360° Trim Editor** — visually mark the exact start and end of one full rotation with a ghost-overlay alignment tool, or let auto-detection find it for you
- **Video Stabilization** — compensates for camera shake when filming without a tripod (OpenCV feature matching)
- **Background Removal** — AI-powered (rembg/u2net) or color-threshold removal with transparent PNG output
- **Google Photos Import** — paste a Google Photos shared link to download the video directly
- **Squarespace-Ready Output** — generates a self-contained HTML/JS/CSS viewer with no external dependencies
- **Cross-Platform** — builds as a standalone .exe (Windows) and .app (macOS) via GitHub Actions

## How It Works

```
Video Input ──► Trim 360° ──► Extract Frames ──► Stabilize ──► Resize + BG Remove ──► Sprite Sheet ──► Viewer Code
  (file or       (optional)     (ffmpeg)        (optional)      (Pillow/rembg)         (grid PNG)      (HTML/JS/CSS)
   Google Photos)
```

1. **Input** — Select a local video file or paste a Google Photos shared link
2. **Trim** — Open the trim editor to mark one full rotation, or use Auto-Detect (SSIM-based)
3. **Stabilize** — If filmed handheld, enable stabilization to lock the product in place
4. **Extract** — Evenly samples frames from the trimmed range (e.g. 36 frames for 10° intervals)
5. **Process** — Resizes frames and optionally removes backgrounds (AI or color threshold)
6. **Assemble** — Tiles all frames into a single optimized grid image
7. **Generate** — Produces a self-contained HTML/JS/CSS snippet for Squarespace

## Requirements

- **Python 3.10+**
- **ffmpeg** — auto-downloaded via `static-ffmpeg`, or install manually from [ffmpeg.org](https://ffmpeg.org/download.html)

## Installation

```bash
git clone https://github.com/nonlineartom/tuntable.git
cd tuntable
pip install -r requirements.txt
```

## Usage

### Run the GUI

```bash
python main.py
```

### Step-by-step

1. **Select Video** — Browse for a local file, or paste a Google Photos shared link and click Download.

2. **Stabilization** — Check "Handheld video (no tripod)" if the camera wasn't on a tripod. This aligns frames using feature matching to remove shake.

3. **Trim 360° Rotation** — Click "Open Trim Editor" to mark exactly one full rotation:
   - The editor loads video thumbnails for instant scrubbing
   - Click **Set Start Frame** — a greyscale ghost overlay appears at 30% opacity
   - Scrub forward until the product visually aligns with the ghost (= full 360°)
   - Click **Set End Frame**, or use **Auto-Detect 360°** for automatic SSIM-based detection
   - Accept to lock the range

4. **Configure Settings:**

   | Setting | Default | Options | Description |
   |---------|---------|---------|-------------|
   | Frames | 36 | 18, 24, 36, 48, 72 | Number of rotation angles |
   | Frame width | 800px | 400–1200px | Output resolution per frame |
   | Quality | 80 | 50–95 | JPEG/WebP compression quality |
   | Format | JPEG | JPEG, WebP | Auto-switches to PNG with background removal |
   | Interaction | Both | Drag, Hover, Both | How users rotate the product |

5. **Background Removal (optional):**
   - **AI (rembg)** — neural network removal, handles any background (~176MB model downloads on first use)
   - **Color threshold** — fast removal for uniform white/grey backgrounds, with adjustable tolerance
   - Preview before committing — shows 3 sample frames with before/after on checkerboard

6. **Generate** — Click "Generate 360° Viewer". Progress shows each pipeline step.

### Output Files

```
output/
├── sprite_sheet.jpg   # or .png with background removal
├── viewer.html        # paste into a Squarespace Code Block
└── README.txt         # deployment instructions
```

## Deploying to Squarespace

1. **Upload the sprite sheet** — Go to Design > Custom CSS > Manage Custom Files, upload the sprite sheet, click its filename to copy the URL
2. **Edit the code** — Open `viewer.html`, replace `PASTE_YOUR_IMAGE_URL_HERE` with your URL
3. **Add to page** — Edit your product page, add a Code Block, paste the viewer code, uncheck "Display Source"
4. **Test** — Preview, drag to rotate, test on mobile

## Building Standalone Executables

Pre-built executables are available from [GitHub Actions](https://github.com/nonlineartom/tuntable/actions) — download the latest Relathed-Windows or Relathed-macOS artifacts.

To build manually:

```bash
pip install pyinstaller

# macOS
pyinstaller build/relathed_mac.spec

# Windows (must run on Windows)
pyinstaller build/relathed_win.spec
```

## Input Video Tips

- **One full 360° rotation** — slightly longer is fine, the trim editor handles it
- **Consistent rotation speed** — the turntable should rotate at a constant rate
- **Clean background** — white or neutral works best for background removal
- **Tripod recommended** — but handheld works with stabilization enabled
- **Good lighting** — even, diffused lighting avoids harsh shadows
- **1080p or 4K** — higher resolution source = better quality output
- **25–50 fps** — standard frame rates work fine

## Technical Details

- Sprite sheets use a grid layout (not strip) to stay within the 16,384px browser texture limit
- The viewer uses CSS `background-position` to switch frames — no canvas, no WebGL, no external dependencies
- All JavaScript is vanilla ES5 in an IIFE, fully scoped to the viewer element
- Touch events use `touch-action: pan-y` for vertical scrolling while capturing horizontal drag
- Frame stabilization uses ORB feature detection with RANSAC-filtered affine transforms
- Auto-detect uses SSIM (structural similarity) with a two-pass coarse+refine search
- Background removal supports both AI (rembg/u2net) and OpenCV color thresholding
- Google Photos import parses the shared page HTML for direct video download URLs

## License

MIT
