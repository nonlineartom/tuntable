"""Trim editor window for selecting the exact 360-degree rotation range."""

import threading
import tkinter as tk
from tkinter import ttk, messagebox

from PIL import Image, ImageTk

import config
from frame_cache import extract_thumbnail_strip
from auto_detect import detect_360_endpoint, is_ssim_available


class TrimEditor(tk.Toplevel):
    """Modal dialog for selecting start/end frames of a 360-degree rotation."""

    def __init__(self, parent, video_path, video_info):
        super().__init__(parent)
        self.title("Relathed \u2014 Trim 360\u00b0 Rotation")
        self.resizable(False, False)
        self.transient(parent)
        self.grab_set()

        self.video_path = video_path
        self.video_info = video_info
        self.fps = video_info["fps"]
        self.total_frames = video_info["total_frames"]

        # State
        self.thumbnails = []      # List of PIL Images
        self.frame_map = []       # Thumbnail index → actual frame number
        self.ghost_image = None   # Greyscale PIL Image for overlay
        self.start_frame = None
        self.end_frame = None
        self.result = None        # Set on Accept: (start_frame, end_frame)

        # PhotoImage references to prevent GC
        self._photo_ref = None

        self._build_ui()
        self._center_on_parent(parent)
        self._load_thumbnails()

    def _build_ui(self):
        main = ttk.Frame(self, padding=12)
        main.pack(fill="both", expand=True)

        # Frame viewer canvas
        self.canvas = tk.Canvas(
            main,
            width=config.TRIM_DISPLAY_WIDTH,
            height=400,
            bg="#222222",
            highlightthickness=0,
        )
        self.canvas.pack()

        # Loading label (shown while thumbnails are loading)
        self.loading_label = ttk.Label(
            main, text="Loading video thumbnails...", foreground="gray"
        )
        self.loading_label.pack(pady=4)

        # Progress bar for loading
        self.load_progress = ttk.Progressbar(main, mode="determinate", maximum=100)
        self.load_progress.pack(fill="x", pady=(0, 8))

        # Timeline slider
        self.slider_var = tk.IntVar(value=0)
        self.slider = ttk.Scale(
            main,
            from_=0,
            to=0,
            variable=self.slider_var,
            orient="horizontal",
            command=self._on_slider_move,
        )
        self.slider.pack(fill="x")
        self.slider.config(state="disabled")

        # Frame counter
        self.frame_label = ttk.Label(main, text="Frame 0 / 0")
        self.frame_label.pack(pady=(2, 8))

        # Buttons row
        btn_row = ttk.Frame(main)
        btn_row.pack(fill="x", pady=4)

        self.start_btn = ttk.Button(
            btn_row, text="Set Start Frame", command=self._set_start, state="disabled"
        )
        self.start_btn.pack(side="left", padx=4)

        self.end_btn = ttk.Button(
            btn_row, text="Set End Frame", command=self._set_end, state="disabled"
        )
        self.end_btn.pack(side="left", padx=4)

        self.auto_btn = ttk.Button(
            btn_row, text="Auto-Detect 360\u00b0", command=self._auto_detect, state="disabled"
        )
        self.auto_btn.pack(side="left", padx=4)
        if not is_ssim_available():
            self.auto_btn.config(state="disabled")

        # Info labels
        info_row = ttk.Frame(main)
        info_row.pack(fill="x", pady=4)

        self.start_label = ttk.Label(info_row, text="Start: not set", foreground="gray")
        self.start_label.pack(side="left", padx=8)

        self.end_label = ttk.Label(info_row, text="End: not set", foreground="gray")
        self.end_label.pack(side="left", padx=8)

        self.range_label = ttk.Label(info_row, text="", foreground="gray")
        self.range_label.pack(side="left", padx=8)

        # Status label for auto-detect
        self.status_label = ttk.Label(main, text="", foreground="gray")
        self.status_label.pack(pady=2)

        # Accept / Cancel
        action_row = ttk.Frame(main)
        action_row.pack(fill="x", pady=(8, 0))

        self.accept_btn = ttk.Button(
            action_row, text="Accept", command=self._accept, state="disabled"
        )
        self.accept_btn.pack(side="left", padx=4)

        ttk.Button(action_row, text="Cancel", command=self._cancel).pack(side="right", padx=4)

    def _center_on_parent(self, parent):
        self.update_idletasks()
        pw = parent.winfo_width()
        ph = parent.winfo_height()
        px = parent.winfo_x()
        py = parent.winfo_y()
        w = self.winfo_width()
        h = self.winfo_height()
        x = px + (pw // 2) - (w // 2)
        y = py + (ph // 2) - (h // 2)
        self.geometry(f"+{x}+{y}")

    # --- Thumbnail loading ---

    def _load_thumbnails(self):
        """Load thumbnails in a background thread."""
        def worker():
            try:
                images, frame_numbers = extract_thumbnail_strip(
                    self.video_path, count=150, width=config.TRIM_THUMBNAIL_WIDTH
                )
                self.after(0, self._on_thumbnails_loaded, images, frame_numbers)
            except Exception as e:
                self.after(0, self._on_load_error, str(e))

        threading.Thread(target=worker, daemon=True).start()

    def _on_thumbnails_loaded(self, images, frame_numbers):
        self.thumbnails = images
        self.frame_map = frame_numbers
        self.loading_label.config(text="")
        self.load_progress.pack_forget()

        # Configure slider
        self.slider.config(to=len(self.thumbnails) - 1, state="normal")
        self.start_btn.config(state="normal")
        self.end_btn.config(state="normal")
        if is_ssim_available():
            self.auto_btn.config(state="normal")

        # Show first frame
        self._display_frame(0)

    def _on_load_error(self, error_msg):
        self.loading_label.config(text=f"Error: {error_msg}", foreground="red")

    # --- Frame display ---

    def _display_frame(self, thumb_index):
        """Display a thumbnail in the canvas, with ghost overlay if set."""
        if not self.thumbnails or thumb_index >= len(self.thumbnails):
            return

        current = self.thumbnails[thumb_index].copy()

        # Scale to display size
        display_w = config.TRIM_DISPLAY_WIDTH
        scale = display_w / current.width
        display_h = int(current.height * scale)
        current = current.resize((display_w, display_h), Image.LANCZOS)

        # Apply ghost overlay if start frame is set
        if self.ghost_image is not None:
            ghost_resized = self.ghost_image.resize((display_w, display_h), Image.LANCZOS)
            current = Image.blend(current, ghost_resized, config.TRIM_GHOST_OPACITY)

        # Update canvas size
        self.canvas.config(width=display_w, height=display_h)

        photo = ImageTk.PhotoImage(current)
        self._photo_ref = photo
        self.canvas.delete("all")
        self.canvas.create_image(0, 0, anchor="nw", image=photo)

        # Update frame counter
        frame_num = self.frame_map[thumb_index] if thumb_index < len(self.frame_map) else 0
        self.frame_label.config(text=f"Frame {frame_num} / {self.total_frames}")

    def _on_slider_move(self, value):
        """Called when the timeline slider is moved."""
        idx = int(float(value))
        self._display_frame(idx)

    # --- Start / End frame ---

    def _set_start(self):
        idx = int(self.slider_var.get())
        if idx < len(self.frame_map):
            self.start_frame = self.frame_map[idx]
        else:
            self.start_frame = 0

        self.start_label.config(
            text=f"Start: Frame {self.start_frame}", foreground="black"
        )

        # Create ghost image: greyscale version of current thumbnail
        current = self.thumbnails[idx].copy()
        self.ghost_image = current.convert("L").convert("RGB")

        # Refresh display with ghost
        self._display_frame(idx)
        self._update_range_info()
        self.status_label.config(text="Ghost overlay active. Scrub forward to find where it aligns.")

    def _set_end(self):
        idx = int(self.slider_var.get())
        if idx < len(self.frame_map):
            self.end_frame = self.frame_map[idx]
        else:
            self.end_frame = self.total_frames - 1

        self.end_label.config(
            text=f"End: Frame {self.end_frame}", foreground="black"
        )
        self._update_range_info()

    def _update_range_info(self):
        if self.start_frame is not None and self.end_frame is not None:
            if self.end_frame > self.start_frame:
                frame_range = self.end_frame - self.start_frame
                self.range_label.config(
                    text=f"Range: {frame_range} frames",
                    foreground="black",
                )
                self.accept_btn.config(state="normal")
            else:
                self.range_label.config(
                    text="End must be after start",
                    foreground="red",
                )
                self.accept_btn.config(state="disabled")

    # --- Auto-detect ---

    def _auto_detect(self):
        if self.start_frame is None:
            messagebox.showinfo(
                "Set Start First",
                "Please set the start frame before auto-detecting the end frame."
            )
            return

        self.auto_btn.config(state="disabled")
        self.status_label.config(text="Auto-detecting 360\u00b0 rotation endpoint...")

        def worker():
            try:
                result = detect_360_endpoint(
                    self.video_path,
                    self.start_frame,
                    self.fps,
                    self.total_frames,
                    progress_callback=lambda msg, pct=None: self.after(
                        0, self._update_auto_status, msg, pct
                    ),
                )
                self.after(0, self._on_auto_complete, result)
            except Exception as e:
                self.after(0, self._on_auto_error, str(e))

        threading.Thread(target=worker, daemon=True).start()

    def _update_auto_status(self, message, percent=None):
        self.status_label.config(text=message)
        if percent is not None:
            self.load_progress.pack(fill="x", pady=(0, 8))
            self.load_progress["value"] = percent

    def _on_auto_complete(self, result):
        self.auto_btn.config(state="normal")
        self.load_progress.pack_forget()

        if result is None:
            self.status_label.config(
                text="Could not auto-detect 360\u00b0 point. Please set end frame manually.",
                foreground="orange",
            )
            return

        best_frame, score = result
        self.end_frame = best_frame
        self.end_label.config(text=f"End: Frame {best_frame}", foreground="black")
        self.status_label.config(
            text=f"Auto-detected at frame {best_frame} (confidence: {score:.1%})",
            foreground="green",
        )

        # Move slider to detected position
        closest_idx = self._frame_to_slider(best_frame)
        self.slider_var.set(closest_idx)
        self._display_frame(closest_idx)
        self._update_range_info()

    def _on_auto_error(self, error_msg):
        self.auto_btn.config(state="normal")
        self.load_progress.pack_forget()
        self.status_label.config(text=f"Auto-detect error: {error_msg}", foreground="red")

    def _frame_to_slider(self, frame_num):
        """Find the closest slider index for a given frame number."""
        if not self.frame_map:
            return 0
        closest = 0
        min_diff = abs(self.frame_map[0] - frame_num)
        for i, fn in enumerate(self.frame_map):
            diff = abs(fn - frame_num)
            if diff < min_diff:
                min_diff = diff
                closest = i
        return closest

    # --- Accept / Cancel ---

    def _accept(self):
        if self.start_frame is None or self.end_frame is None:
            messagebox.showwarning("Incomplete", "Please set both start and end frames.")
            return

        if self.end_frame <= self.start_frame:
            messagebox.showwarning("Invalid Range", "End frame must be after start frame.")
            return

        self.result = (self.start_frame, self.end_frame)
        self.destroy()

    def _cancel(self):
        self.result = None
        self.destroy()
