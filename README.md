# Tuntable

**Convert turntable product videos into interactive 360° viewers for Squarespace.**

Tuntable is a desktop app that takes an MP4 video of a product rotating on a turntable and generates an interactive, drag-to-rotate viewer that you can embed directly on your Squarespace product pages.

![Tuntable GUI](docs/gui_screenshot.png)

## How It Works

Tuntable processes your video in four steps:

```
MP4 Video ──► Extract Frames ──► Build Sprite Sheet ──► Generate Code Snippet
                  (ffmpeg)           (Pillow)              (HTML/JS/CSS)
```

1. **Frame Extraction** — Evenly samples frames from your video using ffmpeg (e.g. 36 frames for 10° intervals)
2. **Frame Processing** — Resizes each frame to a web-friendly resolution (default 800px wide)
3. **Sprite Sheet Assembly** — Tiles all frames into a single optimized grid image (e.g. 6x6 for 36 frames)
4. **Code Generation** — Produces a self-contained HTML/JS/CSS snippet that displays the sprite sheet as an interactive 360° viewer

### Sprite Sheet Output

The app creates a single image containing all rotation frames arranged in a grid:

![Sprite Sheet Example](docs/demo_output/sprite_sheet.jpg)

*Example: 36 frames arranged in a 6x6 grid. Each cell is one angle of the product rotation.*

### Interactive Viewer

The generated HTML/JS/CSS code snippet creates an interactive viewer with:

- **Click + drag** to rotate the product left/right (desktop and mobile)
- **Hover** to rotate based on cursor position (optional)
- **Touch drag** support for mobile devices
- **Responsive** layout that adapts to any container width
- **Progressive loading** with a pulse animation while the sprite sheet loads
- **"Drag to rotate" hint** that fades after first interaction

The viewer works by changing the `background-position` of the sprite sheet image to show different frames as the user interacts.

## Requirements

- **Python 3.10+**
- **ffmpeg** — installed on your system ([download](https://ffmpeg.org/download.html)) or auto-downloaded via the `static-ffmpeg` package

## Installation

```bash
# Clone the repo
git clone https://github.com/nonlineartom/tuntable.git
cd tuntable

# Install Python dependencies
pip install -r requirements.txt
```

## Usage

### Run the GUI

```bash
python main.py
```

### Step-by-step

1. **Select Video** — Click Browse and choose your turntable MP4. The video should show the product making exactly one full 360° rotation.

2. **Configure Settings:**

   | Setting | Default | Options | Description |
   |---------|---------|---------|-------------|
   | Frames | 36 | 18, 24, 36, 48, 72 | Number of rotation angles. 36 is the standard for smooth rotation. |
   | Frame width | 800px | 400–1200px | Output resolution per frame. 800px is sharp on retina displays. |
   | Quality | 80 | 50–95 | JPEG/WebP compression quality. Higher = better image, larger file. |
   | Format | JPEG | JPEG, WebP | JPEG is universally supported. WebP saves ~30% file size. |
   | Interaction | Both | Drag, Hover, Both | How users rotate the product on your site. |

3. **Choose Output Folder** — Where the generated files will be saved.

4. **Click "Generate 360° Viewer"** — The app extracts frames, builds the sprite sheet, and generates the code. Progress is shown in the status bar.

### Output Files

The app generates three files in your output folder:

```
output/
├── sprite_sheet.jpg   # The sprite sheet image (upload to Squarespace)
├── viewer.html        # The code snippet (paste into a Code Block)
└── README.txt         # Step-by-step deployment instructions
```

## Deploying to Squarespace

### 1. Upload the sprite sheet

- Log into your Squarespace site editor
- Go to **Design > Custom CSS > Manage Custom Files**
- Upload `sprite_sheet.jpg`
- Click the filename to copy its URL

*Alternative:* Add a temporary Image Block, upload the sprite sheet, right-click the image > "Copy Image Address", then delete the block.

### 2. Edit the code snippet

Open `viewer.html` in a text editor and replace:

```
PASTE_YOUR_IMAGE_URL_HERE
```

with the URL you copied in step 1.

### 3. Add to your product page

- Edit your product page in Squarespace
- Add a **Code Block** where you want the 360° viewer
- Paste the entire contents of `viewer.html`
- Make sure **"Display Source"** is **unchecked**
- Save and publish

### 4. Test it

- Preview your page — you should see the product image
- Click and drag left/right to rotate
- Test on mobile — touch drag should work

## Customization

The generated `viewer.html` contains a `cfg` object you can tweak:

```javascript
var cfg = {
    frames: 36,       // total frame count
    cols: 6,           // sprite sheet columns
    rows: 6,           // sprite sheet rows
    mode: 'both',      // 'drag', 'hover', or 'both'
    sensitivity: 4     // drag sensitivity (higher = slower rotation)
};
```

You can also adjust the `max-width` in the container's inline style to control the viewer's maximum display width.

## Building Standalone Executables

Pre-built executables are available from [GitHub Actions](https://github.com/nonlineartom/tuntable/actions) — download the latest artifacts.

To build manually:

```bash
pip install pyinstaller

# macOS .app bundle
pyinstaller build/tuntable_mac.spec

# Windows .exe (must be run on Windows)
pyinstaller build/tuntable_win.spec
```

Builds are output to the `dist/` directory.

## Input Video Tips

For best results:

- **Exactly one full 360° rotation** — the video should start and end at the same angle
- **Consistent speed** — the turntable should rotate at a constant rate
- **Clean background** — a white or neutral background works best (you can also use a green screen)
- **Stable camera** — use a tripod, no camera movement
- **Good lighting** — even, diffused lighting avoids harsh shadows
- **1080p or 4K** — higher resolution source means better quality frames
- **25–50 fps** — standard frame rates work fine

## Technical Details

- The sprite sheet uses a grid layout (not a strip) to stay within browser texture limits of 16,384px
- The viewer uses CSS `background-position` to switch frames — no canvas, no WebGL, no external dependencies
- All JavaScript is vanilla ES5 wrapped in an IIFE, scoped to the viewer element
- Touch events use `touch-action: pan-y` to allow vertical page scrolling while capturing horizontal drag
- The first frame displays immediately; a preload mechanism removes the loading animation once the full sprite sheet is cached

## License

MIT
