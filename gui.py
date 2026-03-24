"""Tkinter GUI for Relathed — a second turn."""

import os
import sys
import platform
import subprocess
import threading
import tkinter as tk
from tkinter import ttk, filedialog, messagebox, colorchooser

from PIL import Image, ImageTk

import config
from pipeline import run_pipeline, run_preview
from bg_removal import is_rembg_available, is_opencv_available, is_rembg_model_downloaded
from stabilizer import is_stabilization_available
from google_photos import is_google_photos_url, download_google_photos_video
from utils import probe_video


class RelathedApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Relathed \u2014 a second turn")
        self.root.resizable(False, False)

        # State
        self.video_path = tk.StringVar()
        self.output_dir = tk.StringVar(
            value=os.path.join(os.path.expanduser("~"), "Desktop", "relathed_output")
        )
        self.frame_count = tk.IntVar(value=config.DEFAULT_FRAME_COUNT)
        self.frame_width = tk.IntVar(value=config.DEFAULT_FRAME_WIDTH)
        self.quality = tk.IntVar(value=config.DEFAULT_QUALITY)
        self.fmt = tk.StringVar(value=config.DEFAULT_FORMAT)
        self.mode = tk.StringVar(value=config.DEFAULT_MODE)
        self.status_text = tk.StringVar(value="Ready")
        self.processing = False

        # Background removal state
        self.bg_method = tk.StringVar(value=config.BG_REMOVE_NONE)
        self.bg_color = None  # (R, G, B) or None for auto-detect
        self.bg_auto_detect = tk.BooleanVar(value=True)
        self.bg_tolerance = tk.IntVar(value=config.DEFAULT_BG_TOLERANCE)

        # Stabilization state
        self.stabilize = tk.BooleanVar(value=config.STABILIZE_DEFAULT)

        # Trim state
        self.trim_start = None  # Frame number or None
        self.trim_end = None    # Frame number or None

        # Google Photos temp video path (cleaned up on close)
        self._gphoto_temp_path = None

        self._build_ui()
        self._center_window()

    def _center_window(self):
        self.root.update_idletasks()
        w = self.root.winfo_width()
        h = self.root.winfo_height()
        x = (self.root.winfo_screenwidth() // 2) - (w // 2)
        y = (self.root.winfo_screenheight() // 2) - (h // 2)
        self.root.geometry(f"+{x}+{y}")

    def _build_ui(self):
        pad = {"padx": 12, "pady": 4}
        section_pad = {"padx": 12, "pady": (12, 4)}

        # --- Video selection ---
        lf1 = ttk.LabelFrame(self.root, text="1. Select Video", padding=8)
        lf1.pack(fill="x", **section_pad)

        # Local file row
        file_row = ttk.Frame(lf1)
        file_row.pack(fill="x")
        ttk.Label(file_row, text="File:").pack(side="left")
        ttk.Entry(file_row, textvariable=self.video_path, state="readonly").pack(
            side="left", fill="x", expand=True, padx=(4, 0)
        )
        ttk.Button(file_row, text="Browse\u2026", command=self._browse_video).pack(
            side="right", padx=(6, 0)
        )

        # Google Photos URL row
        url_row = ttk.Frame(lf1)
        url_row.pack(fill="x", pady=(4, 0))
        ttk.Label(url_row, text="or Google Photos URL:").pack(side="left")
        self.gphoto_url_var = tk.StringVar()
        self.gphoto_entry = ttk.Entry(url_row, textvariable=self.gphoto_url_var)
        self.gphoto_entry.pack(side="left", fill="x", expand=True, padx=(4, 0))
        self.gphoto_btn = ttk.Button(url_row, text="Download", command=self._download_gphoto)
        self.gphoto_btn.pack(side="right", padx=(6, 0))

        # Stabilization toggle
        stab_row = ttk.Frame(lf1)
        stab_row.pack(fill="x", pady=(4, 0))
        self.stab_cb = ttk.Checkbutton(
            stab_row,
            text="Handheld video (no tripod) \u2014 apply stabilization",
            variable=self.stabilize,
        )
        self.stab_cb.pack(side="left")
        if not is_stabilization_available():
            self.stab_cb.config(state="disabled")

        # --- Trim 360 Rotation ---
        lf_trim = ttk.LabelFrame(self.root, text="2. Trim 360\u00b0 Rotation", padding=8)
        lf_trim.pack(fill="x", **section_pad)

        trim_row = ttk.Frame(lf_trim)
        trim_row.pack(fill="x")

        self.trim_editor_btn = ttk.Button(
            trim_row, text="Open Trim Editor", command=self._open_trim_editor
        )
        self.trim_editor_btn.pack(side="left")

        self.trim_status_label = ttk.Label(
            trim_row, text="No trim set (full video)", foreground="gray"
        )
        self.trim_status_label.pack(side="left", padx=(12, 0))

        self.trim_clear_btn = ttk.Button(
            trim_row, text="Clear", command=self._clear_trim
        )
        # Hidden until trim is set

        # --- Settings ---
        lf2 = ttk.LabelFrame(self.root, text="3. Settings", padding=8)
        lf2.pack(fill="x", **section_pad)

        # Frame count
        row = ttk.Frame(lf2)
        row.pack(fill="x", pady=2)
        ttk.Label(row, text="Frames:").pack(side="left")
        for val in config.FRAME_COUNT_OPTIONS:
            ttk.Radiobutton(row, text=str(val), variable=self.frame_count, value=val).pack(
                side="left", padx=4
            )

        # Frame width slider
        row = ttk.Frame(lf2)
        row.pack(fill="x", pady=2)
        ttk.Label(row, text="Frame width:").pack(side="left")
        self.width_label = ttk.Label(row, text=f"{self.frame_width.get()}px")
        self.width_label.pack(side="right")
        ttk.Scale(
            row,
            from_=config.MIN_FRAME_WIDTH,
            to=config.MAX_FRAME_WIDTH,
            variable=self.frame_width,
            orient="horizontal",
            command=lambda v: self.width_label.config(text=f"{int(float(v))}px"),
        ).pack(side="left", fill="x", expand=True, padx=6)

        # Quality slider
        row = ttk.Frame(lf2)
        row.pack(fill="x", pady=2)
        ttk.Label(row, text="Quality:").pack(side="left")
        self.quality_label = ttk.Label(row, text=str(self.quality.get()))
        self.quality_label.pack(side="right")
        self.quality_scale = ttk.Scale(
            row,
            from_=config.MIN_QUALITY,
            to=config.MAX_QUALITY,
            variable=self.quality,
            orient="horizontal",
            command=lambda v: self.quality_label.config(text=str(int(float(v)))),
        )
        self.quality_scale.pack(side="left", fill="x", expand=True, padx=6)

        # Format
        row = ttk.Frame(lf2)
        row.pack(fill="x", pady=2)
        ttk.Label(row, text="Format:").pack(side="left")
        self.fmt_jpeg_rb = ttk.Radiobutton(
            row, text="JPEG", variable=self.fmt, value=config.FORMAT_JPEG
        )
        self.fmt_jpeg_rb.pack(side="left", padx=4)
        self.fmt_webp_rb = ttk.Radiobutton(
            row, text="WebP", variable=self.fmt, value=config.FORMAT_WEBP
        )
        self.fmt_webp_rb.pack(side="left", padx=4)
        self.fmt_png_label = ttk.Label(row, text="(PNG forced for transparency)")
        self.fmt_png_label.pack(side="left", padx=4)
        self.fmt_png_label.pack_forget()  # hidden by default

        # Interaction mode
        row = ttk.Frame(lf2)
        row.pack(fill="x", pady=2)
        ttk.Label(row, text="Interaction:").pack(side="left")
        ttk.Radiobutton(row, text="Drag", variable=self.mode, value=config.MODE_DRAG).pack(
            side="left", padx=4
        )
        ttk.Radiobutton(row, text="Hover", variable=self.mode, value=config.MODE_HOVER).pack(
            side="left", padx=4
        )
        ttk.Radiobutton(row, text="Both", variable=self.mode, value=config.MODE_BOTH).pack(
            side="left", padx=4
        )

        # --- Background Removal ---
        lf_bg = ttk.LabelFrame(self.root, text="4. Background Removal (optional)", padding=8)
        lf_bg.pack(fill="x", **section_pad)

        # Method radio buttons
        row = ttk.Frame(lf_bg)
        row.pack(fill="x", pady=2)
        ttk.Label(row, text="Method:").pack(side="left")
        ttk.Radiobutton(
            row, text="None", variable=self.bg_method, value=config.BG_REMOVE_NONE
        ).pack(side="left", padx=4)

        self.bg_ai_rb = ttk.Radiobutton(
            row, text="AI (rembg)", variable=self.bg_method, value=config.BG_REMOVE_AI
        )
        self.bg_ai_rb.pack(side="left", padx=4)
        if not is_rembg_available():
            self.bg_ai_rb.config(state="disabled")

        self.bg_color_rb = ttk.Radiobutton(
            row, text="Color threshold", variable=self.bg_method, value=config.BG_REMOVE_COLOR
        )
        self.bg_color_rb.pack(side="left", padx=4)
        if not is_opencv_available():
            self.bg_color_rb.config(state="disabled")

        # AI info sub-panel
        self.ai_info_frame = ttk.Frame(lf_bg)
        self.ai_info_label = ttk.Label(self.ai_info_frame, text="", foreground="gray")
        self.ai_info_label.pack(side="left", padx=4)

        # Color threshold sub-panel
        self.color_opts_frame = ttk.Frame(lf_bg)

        color_row1 = ttk.Frame(self.color_opts_frame)
        color_row1.pack(fill="x", pady=2)
        self.auto_detect_cb = ttk.Checkbutton(
            color_row1,
            text="Auto-detect background color",
            variable=self.bg_auto_detect,
            command=self._on_auto_detect_toggle,
        )
        self.auto_detect_cb.pack(side="left")

        self.pick_color_btn = ttk.Button(
            color_row1, text="Pick color\u2026", command=self._pick_bg_color, state="disabled"
        )
        self.pick_color_btn.pack(side="left", padx=(12, 4))

        self.color_swatch = tk.Canvas(color_row1, width=20, height=20, highlightthickness=1)
        self.color_swatch.pack(side="left")
        self._update_swatch()

        color_row2 = ttk.Frame(self.color_opts_frame)
        color_row2.pack(fill="x", pady=2)
        ttk.Label(color_row2, text="Tolerance:").pack(side="left")
        self.tolerance_label = ttk.Label(color_row2, text=str(self.bg_tolerance.get()))
        self.tolerance_label.pack(side="right")
        ttk.Scale(
            color_row2,
            from_=5,
            to=100,
            variable=self.bg_tolerance,
            orient="horizontal",
            command=lambda v: self.tolerance_label.config(text=str(int(float(v)))),
        ).pack(side="left", fill="x", expand=True, padx=6)

        # Preview button (shown when bg removal is enabled)
        self.preview_btn = ttk.Button(lf_bg, text="Preview Background Removal", command=self._preview)
        # hidden by default

        # Trace bg_method changes
        self.bg_method.trace_add("write", self._on_bg_method_change)

        # --- Output ---
        lf3 = ttk.LabelFrame(self.root, text="5. Output", padding=8)
        lf3.pack(fill="x", **section_pad)

        entry_frame2 = ttk.Frame(lf3)
        entry_frame2.pack(fill="x")
        ttk.Entry(entry_frame2, textvariable=self.output_dir).pack(
            side="left", fill="x", expand=True
        )
        ttk.Button(entry_frame2, text="Browse\u2026", command=self._browse_output).pack(
            side="right", padx=(6, 0)
        )

        # --- Generate ---
        self.generate_btn = ttk.Button(
            self.root, text="Generate 360\u00b0 Viewer", command=self._generate
        )
        self.generate_btn.pack(fill="x", **section_pad)

        # Progress
        self.progress = ttk.Progressbar(self.root, mode="determinate", maximum=100)
        self.progress.pack(fill="x", **pad)
        ttk.Label(self.root, textvariable=self.status_text).pack(**pad)

    # --- Trim editor ---

    def _open_trim_editor(self):
        video = self.video_path.get()
        if not video or not os.path.isfile(video):
            messagebox.showerror("Error", "Please select a valid video file first.")
            return

        try:
            video_info = probe_video(video)
        except Exception as e:
            messagebox.showerror("Error", f"Could not read video:\n{e}")
            return

        from trim_editor import TrimEditor
        editor = TrimEditor(self.root, video, video_info)
        self.root.wait_window(editor)

        if editor.result is not None:
            self.trim_start, self.trim_end = editor.result
            frame_range = self.trim_end - self.trim_start
            self.trim_status_label.config(
                text=f"Frames {self.trim_start}\u2013{self.trim_end} ({frame_range} frames)",
                foreground="black",
            )
            self.trim_clear_btn.pack(side="right")
        # If cancelled, keep existing trim (if any)

    def _clear_trim(self):
        self.trim_start = None
        self.trim_end = None
        self.trim_status_label.config(text="No trim set (full video)", foreground="gray")
        self.trim_clear_btn.pack_forget()

    # --- Background removal UI callbacks ---

    def _on_bg_method_change(self, *_args):
        method = self.bg_method.get()

        # Hide all sub-panels first
        self.ai_info_frame.pack_forget()
        self.color_opts_frame.pack_forget()
        self.preview_btn.pack_forget()

        if method == config.BG_REMOVE_NONE:
            # Re-enable format and quality controls
            self.fmt_jpeg_rb.config(state="normal")
            self.fmt_webp_rb.config(state="normal")
            self.quality_scale.config(state="normal")
            self.fmt_png_label.pack_forget()
        else:
            # Lock format to PNG, disable quality
            self.fmt.set(config.FORMAT_PNG)
            self.fmt_jpeg_rb.config(state="disabled")
            self.fmt_webp_rb.config(state="disabled")
            self.quality_scale.config(state="disabled")
            self.fmt_png_label.pack(side="left", padx=4)

            # Show preview button
            self.preview_btn.pack(fill="x", pady=(8, 0))

            if method == config.BG_REMOVE_AI:
                self.ai_info_frame.pack(fill="x", pady=2)
                if is_rembg_model_downloaded():
                    self.ai_info_label.config(text="Model: u2net (ready)")
                else:
                    self.ai_info_label.config(
                        text="Model: u2net (~176MB, will download on first use)"
                    )
            elif method == config.BG_REMOVE_COLOR:
                self.color_opts_frame.pack(fill="x", pady=2)

    def _on_auto_detect_toggle(self):
        if self.bg_auto_detect.get():
            self.pick_color_btn.config(state="disabled")
            self.bg_color = None
            self._update_swatch()
        else:
            self.pick_color_btn.config(state="normal")

    def _pick_bg_color(self):
        initial = self.bg_color if self.bg_color else (255, 255, 255)
        hex_color = "#{:02x}{:02x}{:02x}".format(*initial)
        result = colorchooser.askcolor(color=hex_color, title="Pick background color")
        if result and result[0]:
            self.bg_color = tuple(int(c) for c in result[0])
            self._update_swatch()

    def _update_swatch(self):
        color = self.bg_color or (255, 255, 255)
        hex_color = "#{:02x}{:02x}{:02x}".format(*color)
        self.color_swatch.delete("all")
        self.color_swatch.create_rectangle(0, 0, 20, 20, fill=hex_color, outline="gray")

    # --- Preview dialog ---

    def _preview(self):
        video = self.video_path.get()
        if not video or not os.path.isfile(video):
            messagebox.showerror("Error", "Please select a valid video file first.")
            return

        method = self.bg_method.get()
        if method == config.BG_REMOVE_NONE:
            return

        self.preview_btn.config(state="disabled")
        self.status_text.set("Generating preview...")

        bg_color = None if self.bg_auto_detect.get() else self.bg_color

        def worker():
            try:
                results = run_preview(
                    video_path=video,
                    frame_count=self.frame_count.get(),
                    frame_width=self.frame_width.get(),
                    bg_method=method,
                    bg_color=bg_color,
                    bg_tolerance=self.bg_tolerance.get(),
                    start_frame=self.trim_start or 0,
                    end_frame=self.trim_end,
                    progress_callback=lambda msg, pct=None: self.root.after(
                        0, self._update_progress, msg, pct
                    ),
                )
                self.root.after(0, self._show_preview_dialog, results)
            except Exception as e:
                self.root.after(0, self._on_preview_error, str(e))

        threading.Thread(target=worker, daemon=True).start()

    def _on_preview_error(self, error_msg):
        self.preview_btn.config(state="normal")
        self.status_text.set("Ready")
        messagebox.showerror("Preview Error", f"Failed to generate preview:\n\n{error_msg}")

    def _show_preview_dialog(self, results):
        self.preview_btn.config(state="normal")
        self.status_text.set("Ready")

        dialog = tk.Toplevel(self.root)
        dialog.title("Background Removal Preview")
        dialog.resizable(False, False)
        dialog.transient(self.root)
        dialog.grab_set()

        ttk.Label(
            dialog,
            text="Before (top) / After (bottom) \u2014 checkerboard = transparent",
            font=("TkDefaultFont", 10, "bold"),
        ).pack(padx=12, pady=(12, 4))

        frame_container = ttk.Frame(dialog)
        frame_container.pack(padx=12, pady=8)

        dialog._photo_refs = []

        for col_idx, (original, processed) in enumerate(results):
            col_frame = ttk.LabelFrame(
                frame_container, text=f"Frame {col_idx + 1}", padding=4
            )
            col_frame.grid(row=0, column=col_idx, padx=6)

            display_w = min(250, original.width)
            scale = display_w / original.width
            display_h = int(original.height * scale)

            orig_display = original.resize((display_w, display_h), Image.LANCZOS)
            orig_photo = ImageTk.PhotoImage(orig_display)
            dialog._photo_refs.append(orig_photo)
            ttk.Label(col_frame, text="Original:").pack()
            tk.Label(col_frame, image=orig_photo).pack(pady=2)

            checker = self._make_checkerboard(display_w, display_h)
            proc_display = processed.resize((display_w, display_h), Image.LANCZOS)
            checker.paste(proc_display, (0, 0), proc_display)
            proc_photo = ImageTk.PhotoImage(checker)
            dialog._photo_refs.append(proc_photo)
            ttk.Label(col_frame, text="Background removed:").pack()
            tk.Label(col_frame, image=proc_photo).pack(pady=2)

        btn_frame = ttk.Frame(dialog)
        btn_frame.pack(pady=(4, 12))
        ttk.Button(btn_frame, text="Looks good", command=dialog.destroy).pack(
            side="left", padx=8
        )
        ttk.Button(btn_frame, text="Adjust settings", command=dialog.destroy).pack(
            side="left", padx=8
        )

        dialog.update_idletasks()
        px = self.root.winfo_x() + (self.root.winfo_width() // 2) - (dialog.winfo_width() // 2)
        py = self.root.winfo_y() + (self.root.winfo_height() // 2) - (dialog.winfo_height() // 2)
        dialog.geometry(f"+{px}+{py}")

    @staticmethod
    def _make_checkerboard(width, height, tile_size=10):
        """Create a checkerboard pattern image (standard transparency indicator)."""
        import numpy as np
        xs = np.arange(width) // tile_size
        ys = np.arange(height) // tile_size
        grid = (xs[None, :] + ys[:, None]) % 2
        pixels = np.where(grid[:, :, None] == 0, 220, 180).astype(np.uint8)
        pixels = np.broadcast_to(pixels, (height, width, 3)).copy()
        return Image.fromarray(pixels, "RGB")

    # --- File browsing ---

    def _browse_video(self):
        path = filedialog.askopenfilename(
            title="Select turntable video",
            filetypes=[("Video files", "*.mp4 *.mov *.avi *.mkv"), ("All files", "*.*")],
        )
        if path:
            self.video_path.set(path)
            self.gphoto_url_var.set("")  # Clear URL field when file is selected

    def _download_gphoto(self):
        """Download video from a Google Photos shared link."""
        url = self.gphoto_url_var.get().strip()
        if not url:
            messagebox.showerror("Error", "Please paste a Google Photos URL.")
            return

        if not is_google_photos_url(url):
            messagebox.showerror(
                "Error",
                "This doesn't look like a Google Photos link.\n"
                "Expected: photos.app.goo.gl/... or photos.google.com/share/..."
            )
            return

        self.gphoto_btn.config(state="disabled")
        self.status_text.set("Downloading from Google Photos...")
        self.progress["value"] = 0

        def worker():
            try:
                path = download_google_photos_video(
                    url,
                    progress_callback=lambda msg, pct=None: self.root.after(
                        0, self._update_progress, msg, pct
                    ),
                )
                self.root.after(0, self._on_gphoto_complete, path)
            except Exception as e:
                self.root.after(0, self._on_gphoto_error, str(e))

        threading.Thread(target=worker, daemon=True).start()

    def _on_gphoto_complete(self, path):
        self.gphoto_btn.config(state="normal")
        self._gphoto_temp_path = path
        self.video_path.set(path)
        self.status_text.set("Video downloaded from Google Photos")
        self.progress["value"] = 0

    def _on_gphoto_error(self, error_msg):
        self.gphoto_btn.config(state="normal")
        self.status_text.set("Ready")
        self.progress["value"] = 0
        messagebox.showerror("Google Photos Error", f"Download failed:\n\n{error_msg}")

    def _browse_output(self):
        path = filedialog.askdirectory(title="Select output folder")
        if path:
            self.output_dir.set(path)

    # --- Generate ---

    def _generate(self):
        if self.processing:
            return

        video = self.video_path.get()
        if not video or not os.path.isfile(video):
            messagebox.showerror("Error", "Please select a valid video file.")
            return

        output = self.output_dir.get()
        if not output:
            messagebox.showerror("Error", "Please select an output folder.")
            return

        self.processing = True
        self.generate_btn.config(state="disabled")
        self.progress["value"] = 0

        bg_color = None if self.bg_auto_detect.get() else self.bg_color

        def progress_callback(message, percent=None):
            self.root.after(0, self._update_progress, message, percent)

        def worker():
            try:
                result = run_pipeline(
                    video_path=video,
                    output_dir=output,
                    frame_count=self.frame_count.get(),
                    frame_width=self.frame_width.get(),
                    quality=self.quality.get(),
                    fmt=self.fmt.get(),
                    interaction_mode=self.mode.get(),
                    bg_method=self.bg_method.get(),
                    bg_color=bg_color,
                    bg_tolerance=self.bg_tolerance.get(),
                    start_frame=self.trim_start or 0,
                    end_frame=self.trim_end,
                    stabilize=self.stabilize.get(),
                    progress_callback=progress_callback,
                )
                self.root.after(0, self._on_complete, result)
            except Exception as e:
                self.root.after(0, self._on_error, str(e))

        threading.Thread(target=worker, daemon=True).start()

    def _update_progress(self, message, percent):
        self.status_text.set(message)
        if percent is not None:
            self.progress["value"] = percent

    def _on_complete(self, result):
        self.processing = False
        self.generate_btn.config(state="normal")
        self.progress["value"] = 100
        self.status_text.set("Done!")

        msg = (
            f"360\u00b0 viewer generated successfully!\n\n"
            f"Sprite sheet: {result['sheet_size_mb']} MB\n"
            f"Frames: {result['frame_count']} ({result['columns']}x{result['rows']} grid)\n"
            f"Frame size: {result['frame_size'][0]}x{result['frame_size'][1]}px\n\n"
            f"Output folder will open. See README.txt for Squarespace deployment steps."
        )
        messagebox.showinfo("Success", msg)
        self._open_folder(self.output_dir.get())

    def _on_error(self, error_msg):
        self.processing = False
        self.generate_btn.config(state="normal")
        self.progress["value"] = 0
        self.status_text.set("Error")
        messagebox.showerror("Error", f"Processing failed:\n\n{error_msg}")

    def _open_folder(self, path):
        """Open the output folder in the system file manager."""
        try:
            if platform.system() == "Darwin":
                subprocess.Popen(["open", path])
            elif platform.system() == "Windows":
                os.startfile(path)
            else:
                subprocess.Popen(["xdg-open", path])
        except Exception:
            pass
