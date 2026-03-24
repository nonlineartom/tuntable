"""Tkinter GUI for Tuntable."""

import os
import sys
import platform
import subprocess
import threading
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

import config
from pipeline import run_pipeline


class TuntableApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Tuntable — 360° Product Viewer Generator")
        self.root.resizable(False, False)

        # State
        self.video_path = tk.StringVar()
        self.output_dir = tk.StringVar(value=os.path.join(os.path.expanduser("~"), "Desktop", "tuntable_output"))
        self.frame_count = tk.IntVar(value=config.DEFAULT_FRAME_COUNT)
        self.frame_width = tk.IntVar(value=config.DEFAULT_FRAME_WIDTH)
        self.quality = tk.IntVar(value=config.DEFAULT_QUALITY)
        self.fmt = tk.StringVar(value=config.DEFAULT_FORMAT)
        self.mode = tk.StringVar(value=config.DEFAULT_MODE)
        self.status_text = tk.StringVar(value="Ready")
        self.processing = False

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

        entry_frame = ttk.Frame(lf1)
        entry_frame.pack(fill="x")
        ttk.Entry(entry_frame, textvariable=self.video_path, state="readonly").pack(side="left", fill="x", expand=True)
        ttk.Button(entry_frame, text="Browse…", command=self._browse_video).pack(side="right", padx=(6, 0))

        # --- Settings ---
        lf2 = ttk.LabelFrame(self.root, text="2. Settings", padding=8)
        lf2.pack(fill="x", **section_pad)

        # Frame count
        row = ttk.Frame(lf2)
        row.pack(fill="x", pady=2)
        ttk.Label(row, text="Frames:").pack(side="left")
        for val in config.FRAME_COUNT_OPTIONS:
            ttk.Radiobutton(row, text=str(val), variable=self.frame_count, value=val).pack(side="left", padx=4)

        # Frame width slider
        row = ttk.Frame(lf2)
        row.pack(fill="x", pady=2)
        ttk.Label(row, text="Frame width:").pack(side="left")
        self.width_label = ttk.Label(row, text=f"{self.frame_width.get()}px")
        self.width_label.pack(side="right")
        width_scale = ttk.Scale(
            row, from_=config.MIN_FRAME_WIDTH, to=config.MAX_FRAME_WIDTH,
            variable=self.frame_width, orient="horizontal",
            command=lambda v: self.width_label.config(text=f"{int(float(v))}px"),
        )
        width_scale.pack(side="left", fill="x", expand=True, padx=6)

        # Quality slider
        row = ttk.Frame(lf2)
        row.pack(fill="x", pady=2)
        ttk.Label(row, text="Quality:").pack(side="left")
        self.quality_label = ttk.Label(row, text=str(self.quality.get()))
        self.quality_label.pack(side="right")
        quality_scale = ttk.Scale(
            row, from_=config.MIN_QUALITY, to=config.MAX_QUALITY,
            variable=self.quality, orient="horizontal",
            command=lambda v: self.quality_label.config(text=str(int(float(v)))),
        )
        quality_scale.pack(side="left", fill="x", expand=True, padx=6)

        # Format
        row = ttk.Frame(lf2)
        row.pack(fill="x", pady=2)
        ttk.Label(row, text="Format:").pack(side="left")
        ttk.Radiobutton(row, text="JPEG", variable=self.fmt, value=config.FORMAT_JPEG).pack(side="left", padx=4)
        ttk.Radiobutton(row, text="WebP", variable=self.fmt, value=config.FORMAT_WEBP).pack(side="left", padx=4)

        # Interaction mode
        row = ttk.Frame(lf2)
        row.pack(fill="x", pady=2)
        ttk.Label(row, text="Interaction:").pack(side="left")
        ttk.Radiobutton(row, text="Drag", variable=self.mode, value=config.MODE_DRAG).pack(side="left", padx=4)
        ttk.Radiobutton(row, text="Hover", variable=self.mode, value=config.MODE_HOVER).pack(side="left", padx=4)
        ttk.Radiobutton(row, text="Both", variable=self.mode, value=config.MODE_BOTH).pack(side="left", padx=4)

        # --- Output ---
        lf3 = ttk.LabelFrame(self.root, text="3. Output", padding=8)
        lf3.pack(fill="x", **section_pad)

        entry_frame2 = ttk.Frame(lf3)
        entry_frame2.pack(fill="x")
        ttk.Entry(entry_frame2, textvariable=self.output_dir).pack(side="left", fill="x", expand=True)
        ttk.Button(entry_frame2, text="Browse…", command=self._browse_output).pack(side="right", padx=(6, 0))

        # --- Generate ---
        self.generate_btn = ttk.Button(self.root, text="Generate 360° Viewer", command=self._generate)
        self.generate_btn.pack(fill="x", **section_pad)

        # Progress
        self.progress = ttk.Progressbar(self.root, mode="determinate", maximum=100)
        self.progress.pack(fill="x", **pad)
        ttk.Label(self.root, textvariable=self.status_text).pack(**pad)

    def _browse_video(self):
        path = filedialog.askopenfilename(
            title="Select turntable video",
            filetypes=[("Video files", "*.mp4 *.mov *.avi *.mkv"), ("All files", "*.*")],
        )
        if path:
            self.video_path.set(path)

    def _browse_output(self):
        path = filedialog.askdirectory(title="Select output folder")
        if path:
            self.output_dir.set(path)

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
            f"360° viewer generated successfully!\n\n"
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
