"""
ui/main_window.py
MainWindow — root CustomTkinter window.
"""

import os
from typing import List

import customtkinter as ctk

from core.compressor import VideoCompressor
from core.controller import CompressionController
from ui.file_panel import FilePanel
from ui.progress_panel import ProgressPanel
from ui.settings_panel import SettingsPanel

APP_VERSION = "1.0.0"
POLL_INTERVAL_MS = 80   # ms between queue drains (~12.5 fps update rate)


class MainWindow(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("Video Compressor")
        self.minsize(900, 620)
        self.geometry("1100x700")

        icon_path = os.path.join(os.path.dirname(__file__), "..", "assets", "icon.ico")
        if os.path.isfile(icon_path):
            try:
                self.iconbitmap(icon_path)
            except Exception:
                pass

        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("blue")

        self._controller = CompressionController()
        self._last_results: List[dict] = []

        self._build_ui()
        self._start_poll_loop()

    # ------------------------------------------------------------------
    # UI construction
    # ------------------------------------------------------------------

    def _build_ui(self):
        # Row 1 (panels) expands; row 0 (header) and row 2 (footer) are fixed
        self.grid_rowconfigure(1, weight=1)
        self.grid_columnconfigure(0, weight=2)   # left: controls
        self.grid_columnconfigure(1, weight=3)   # right: log — wider

        # ── Header ────────────────────────────────────────────────────
        header = ctk.CTkFrame(self, corner_radius=0, height=52)
        header.grid(row=0, column=0, columnspan=2, sticky="ew")
        header.grid_columnconfigure(0, weight=1)
        header.grid_propagate(False)

        ctk.CTkLabel(
            header,
            text="🎥  Video Compressor",
            font=ctk.CTkFont(size=18, weight="bold"),
            anchor="w",
        ).grid(row=0, column=0, padx=18, pady=12, sticky="w")

        self._theme_btn = ctk.CTkButton(
            header,
            text="☀️  Light Mode",
            width=130,
            height=30,
            command=self._toggle_theme,
            fg_color="transparent",
            border_width=1,
        )
        self._theme_btn.grid(row=0, column=1, padx=18, pady=12, sticky="e")

        # ── Left column (scrollable so it never clips) ─────────────────
        left_scroll = ctk.CTkScrollableFrame(self, label_text="")
        left_scroll.grid(row=1, column=0, padx=(10, 5), pady=(10, 0), sticky="nsew")
        left_scroll.grid_columnconfigure(0, weight=1)

        self._file_panel = FilePanel(
            left_scroll,
            on_files_changed=self._on_files_changed,
            corner_radius=8,
        )
        self._file_panel.grid(row=0, column=0, pady=(0, 8), sticky="ew")

        self._settings_panel = SettingsPanel(left_scroll, corner_radius=8,
                                              on_mode_changed=self._on_mode_changed)
        self._settings_panel.grid(row=1, column=0, pady=(0, 8), sticky="ew")

        # Compress button lives inside the scroll frame too
        self._compress_btn = ctk.CTkButton(
            left_scroll,
            text="🚀  Compress",
            height=50,
            font=ctk.CTkFont(size=16, weight="bold"),
            command=self._on_compress_clicked,
        )
        self._compress_btn.grid(row=2, column=0, pady=(4, 4), sticky="ew")

        self._error_label = ctk.CTkLabel(
            left_scroll,
            text="",
            text_color="#e05252",
            font=ctk.CTkFont(size=11),
            anchor="w",
            wraplength=300,
        )
        self._error_label.grid(row=3, column=0, pady=(0, 8), sticky="ew")

        # ── Right column ──────────────────────────────────────────────
        right = ctk.CTkFrame(self, corner_radius=0)
        right.grid(row=1, column=1, padx=(5, 10), pady=(10, 0), sticky="nsew")
        right.grid_rowconfigure(0, weight=1)
        right.grid_columnconfigure(0, weight=1)

        self._progress_panel = ProgressPanel(right, corner_radius=0, fg_color="transparent")
        self._progress_panel.grid(row=0, column=0, sticky="nsew")

        # ── Footer ────────────────────────────────────────────────────
        footer = ctk.CTkFrame(self, corner_radius=0, height=28)
        footer.grid(row=2, column=0, columnspan=2, sticky="ew")
        footer.grid_propagate(False)

        ctk.CTkLabel(
            footer,
            text=f"Video Compressor v{APP_VERSION}  •  Powered by moviepy + libx264",
            font=ctk.CTkFont(size=10),
            text_color="gray",
        ).grid(row=0, column=0, padx=14, pady=4, sticky="w")

    # ------------------------------------------------------------------
    # Event handlers
    # ------------------------------------------------------------------

    def _on_mode_changed(self, mode: str):
        if mode == "audio":
            self._compress_btn.configure(text="🎵  Extract Audio")
        else:
            self._compress_btn.configure(text="🚀  Compress")

    def _toggle_theme(self):
        if ctk.get_appearance_mode() == "Dark":
            ctk.set_appearance_mode("light")
            self._theme_btn.configure(text="🌙  Dark Mode")
        else:
            ctk.set_appearance_mode("dark")
            self._theme_btn.configure(text="☀️  Light Mode")

    def _on_files_changed(self, paths: List[str]):
        self._error_label.configure(text="")
        if paths:
            dur = VideoCompressor.get_duration(paths[0])
            self._settings_panel.set_duration(dur)
        else:
            self._settings_panel.set_duration(0)

    def _on_compress_clicked(self):
        # validation
        if not self._file_panel.has_files():
            self._show_error("Please select at least one video file.")
            return

        mode       = self._settings_panel.get_mode()
        audio_fmt  = self._settings_panel.get_audio_fmt()

        jobs = self._file_panel.get_jobs(mode=mode, audio_fmt=audio_fmt)
        if not jobs:
            self._show_error("No valid jobs found.")
            return

        if mode == "compress":
            bitrate = self._settings_panel.get_bitrate()
            if not bitrate:
                self._show_error("Please enter a valid bitrate (100 – 10 000).")
                return
            for job in jobs:
                job["bitrate"] = bitrate
        else:
            audio_bitrate = self._settings_panel.get_audio_bitrate()
            for job in jobs:
                job["audio_fmt"]     = audio_fmt
                job["audio_bitrate"] = audio_bitrate

        for job in jobs:
            out_dir = os.path.dirname(job["output_path"])
            if out_dir and not os.path.isdir(out_dir):
                try:
                    os.makedirs(out_dir, exist_ok=True)
                except Exception:
                    self._show_error(f"Cannot write to output folder: {out_dir}")
                    return

        self._error_label.configure(text="")
        self._progress_panel.reset()
        self._set_controls_enabled(False)
        self._last_results = []

        total = len(jobs)

        # ── callbacks ────────────────────────────────────────────────

        def on_log(msg: str):
            if total > 1 and "Job" in msg and " of " in msg:
                try:
                    for line in msg.splitlines():
                        line = line.strip()
                        if "Job" in line and " of " in line:
                            idx_str = line.split("Job")[1].strip().split(" of ")[0].strip()
                            self._progress_panel.start_progress(
                                job_index=int(idx_str) - 1, total=total
                            )
                            break
                except Exception:
                    pass
            self._progress_panel.log(msg)

        def on_progress(pct: float, elapsed: float, eta: float):
            self._progress_panel.update_progress(pct, elapsed, eta)

        def on_job_done(idx: int, _total: int, result: dict):
            self._last_results.append(result)
            if result.get("fmt"):            # audio result
                self._progress_panel.show_audio_result(result)
            else:
                self._progress_panel.show_result(result)

        def on_job_error(idx: int, _total: int, err: str):
            self._progress_panel.stop_progress()
            self._progress_panel.show_error(err)

        def on_batch_complete():
            self._progress_panel.stop_progress()
            if total > 1:
                self._progress_panel.show_batch_complete(total)
            self._set_controls_enabled(True)

        # Label the compress button based on mode
        self._progress_panel.start_progress(job_index=0, total=total)
        self._controller.start_batch(
            jobs=jobs,
            bitrate=self._settings_panel.get_bitrate() if mode == "compress" else "0k",
            on_log=on_log,
            on_job_done=on_job_done,
            on_job_error=on_job_error,
            on_batch_complete=on_batch_complete,
            on_progress=on_progress,
        )

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def _show_error(self, message: str):
        self._error_label.configure(text=f"⚠  {message}")

    def _set_controls_enabled(self, enabled: bool):
        state = "normal" if enabled else "disabled"
        self._compress_btn.configure(state=state)
        self._file_panel.set_enabled(enabled)
        self._settings_panel.set_enabled(enabled)

    # ------------------------------------------------------------------
    # Controller poll loop
    # ------------------------------------------------------------------

    def _start_poll_loop(self):
        self._controller.poll()
        self.after(POLL_INTERVAL_MS, self._start_poll_loop)
