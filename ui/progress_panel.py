"""
ui/progress_panel.py

ProgressPanel — right-column panel with:
  • Scrollable log
  • Live stats bar  (percentage | elapsed | ETA | speed indicator)
  • Determinate progress bar (0 → 100 %)
  • Status label
  • Result card  (original / compressed / saved / time / finished-at)
  • Open Output Folder button
"""

import os
import subprocess
import sys
import time
from typing import Optional

import customtkinter as ctk


def _fmt_time(seconds: float) -> str:
    """Format seconds → m:ss or h:mm:ss."""
    if seconds < 0:
        return "--:--"
    s = int(seconds)
    h, r = divmod(s, 3600)
    m, s = divmod(r, 60)
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m}:{s:02d}"


class ProgressPanel(ctk.CTkFrame):
    def __init__(self, master, **kwargs):
        super().__init__(master, **kwargs)
        self._last_output_path: Optional[str] = None
        self._start_time: float = 0.0
        self._build_ui()

    # ------------------------------------------------------------------
    # Construction
    # ------------------------------------------------------------------

    def _build_ui(self):
        # Row 1 (log box) gets all spare height
        self.grid_rowconfigure(1, weight=1)
        self.grid_columnconfigure(0, weight=1)

        # ── header row ────────────────────────────────────────────────
        hdr = ctk.CTkFrame(self, fg_color="transparent")
        hdr.grid(row=0, column=0, padx=14, pady=(14, 6), sticky="ew")
        hdr.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            hdr,
            text="📋  Compression Log",
            font=ctk.CTkFont(size=14, weight="bold"),
            anchor="w",
        ).grid(row=0, column=0, sticky="w")

        self._job_counter = ctk.CTkLabel(
            hdr,
            text="",
            font=ctk.CTkFont(size=12),
            text_color="gray",
        )
        self._job_counter.grid(row=0, column=1, sticky="e")

        # ── log textbox ───────────────────────────────────────────────
        self._log_box = ctk.CTkTextbox(
            self,
            state="disabled",
            font=ctk.CTkFont(family="Consolas", size=11),
            wrap="word",
        )
        self._log_box.grid(row=1, column=0, padx=14, pady=(0, 8), sticky="nsew")

        # ── live stats bar ────────────────────────────────────────────
        stats = ctk.CTkFrame(self, fg_color=("gray90", "gray20"), corner_radius=6)
        stats.grid(row=2, column=0, padx=14, pady=(0, 6), sticky="ew")
        stats.grid_columnconfigure((0, 1, 2, 3), weight=1)

        lbl_kw = dict(font=ctk.CTkFont(size=11), anchor="center")

        self._stat_pct     = ctk.CTkLabel(stats, text="—", **lbl_kw)
        self._stat_elapsed = ctk.CTkLabel(stats, text="Elapsed: —", **lbl_kw)
        self._stat_eta     = ctk.CTkLabel(stats, text="ETA: —", **lbl_kw)
        self._stat_speed   = ctk.CTkLabel(stats, text="Speed: —", **lbl_kw)

        self._stat_pct    .grid(row=0, column=0, padx=6, pady=6)
        self._stat_elapsed.grid(row=0, column=1, padx=6, pady=6)
        self._stat_eta    .grid(row=0, column=2, padx=6, pady=6)
        self._stat_speed  .grid(row=0, column=3, padx=6, pady=6)

        # ── progress bar ──────────────────────────────────────────────
        self._progress_bar = ctk.CTkProgressBar(self, mode="determinate", height=18)
        self._progress_bar.grid(row=3, column=0, padx=14, pady=(0, 4), sticky="ew")
        self._progress_bar.set(0)

        # ── status label ──────────────────────────────────────────────
        self._status_label = ctk.CTkLabel(
            self,
            text="● Ready",
            font=ctk.CTkFont(size=12),
            text_color="gray",
            anchor="w",
        )
        self._status_label.grid(row=4, column=0, padx=14, pady=(0, 8), sticky="ew")

        # ── result card (hidden by default) ───────────────────────────
        self._result_card = ctk.CTkFrame(self, corner_radius=10)
        self._result_card.grid(row=5, column=0, padx=14, pady=(0, 14), sticky="ew")
        self._result_card.grid_columnconfigure((0, 1, 2, 3), weight=1)
        self._result_card.grid_remove()

        # title
        ctk.CTkLabel(
            self._result_card,
            text="✅  Compression Result",
            font=ctk.CTkFont(size=13, weight="bold"),
        ).grid(row=0, column=0, columnspan=4, pady=(12, 6))

        # divider
        ctk.CTkFrame(
            self._result_card, height=1,
            fg_color=("gray75", "gray35"),
        ).grid(row=1, column=0, columnspan=4, padx=12, sticky="ew")

        # stat cells
        self._rc_orig     = self._make_stat_cell(self._result_card, "Original",    2, 0)
        self._rc_comp     = self._make_stat_cell(self._result_card, "Compressed",  2, 1)
        self._rc_saved    = self._make_stat_cell(self._result_card, "Saved",       2, 2)
        self._rc_time     = self._make_stat_cell(self._result_card, "Time Taken",  2, 3)

        # finished-at label
        self._rc_finished = ctk.CTkLabel(
            self._result_card,
            text="",
            font=ctk.CTkFont(size=11),
            text_color="gray",
        )
        self._rc_finished.grid(row=3, column=0, columnspan=4, pady=(2, 6))

        # open folder button
        self._open_btn = ctk.CTkButton(
            self._result_card,
            text="📂  Open Output Folder",
            command=self._open_output_folder,
            height=34,
        )
        self._open_btn.grid(
            row=4, column=0, columnspan=4, padx=16, pady=(2, 14), sticky="ew"
        )

    # ------------------------------------------------------------------
    # Helper: stat cell in result card
    # ------------------------------------------------------------------

    def _make_stat_cell(
        self, parent, title: str, row: int, col: int
    ) -> ctk.CTkLabel:
        """Return the value label of a two-row (title + value) stat cell."""
        cell = ctk.CTkFrame(parent, fg_color="transparent")
        cell.grid(row=row, column=col, padx=6, pady=10, sticky="ew")
        ctk.CTkLabel(
            cell,
            text=title,
            font=ctk.CTkFont(size=10),
            text_color="gray",
        ).pack()
        val = ctk.CTkLabel(cell, text="—", font=ctk.CTkFont(size=13, weight="bold"))
        val.pack()
        return val

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def log(self, message: str):
        """Append one or more lines to the log and auto-scroll."""
        self._log_box.configure(state="normal")
        self._log_box.insert("end", message + "\n")
        self._log_box.configure(state="disabled")
        self._log_box.see("end")

    def start_progress(self, job_index: int = 0, total: int = 1):
        """Begin a new compression job display."""
        self._start_time = time.time()

        if total > 1:
            self._job_counter.configure(text=f"Job {job_index + 1} of {total}")
        else:
            self._job_counter.configure(text="")

        self._progress_bar.set(0)
        self._status_label.configure(text="⏳  Compressing…", text_color="#f0a500")
        self._reset_stats()
        self._result_card.grid_remove()

    def update_progress(self, pct: float, elapsed_s: float, eta_s: float):
        """
        Called frequently during compression.
        pct:      0–100
        elapsed_s, eta_s: seconds
        """
        pct = max(0.0, min(pct, 100.0))
        self._progress_bar.set(pct / 100.0)

        # percentage with colour
        if pct < 33:
            color = "#e05252"
        elif pct < 66:
            color = "#f0a500"
        else:
            color = "#4caf50"
        self._stat_pct.configure(
            text=f"{pct:.1f}%",
            text_color=color,
            font=ctk.CTkFont(size=13, weight="bold"),
        )

        self._stat_elapsed.configure(text=f"Elapsed: {_fmt_time(elapsed_s)}")

        if pct >= 100.0:
            self._stat_eta.configure(text="ETA: Done")
            self._stat_speed.configure(text="Speed: —")
        else:
            self._stat_eta.configure(text=f"ETA: {_fmt_time(eta_s)}")
            # speed = % per second
            speed = pct / elapsed_s if elapsed_s > 0 else 0
            self._stat_speed.configure(text=f"Speed: {speed:.1f}%/s")

        self._status_label.configure(
            text=f"⏳  Compressing…  {pct:.0f}%",
            text_color="#f0a500",
        )

    def stop_progress(self):
        """Stop/finalise the progress bar."""
        self._progress_bar.set(1.0)

    def show_result(self, result: dict):
        """Show the result card after a successful compression."""
        orig   = result.get("original_size_mb", 0)
        comp   = result.get("compressed_size_mb", 0)
        pct    = result.get("reduction_pct", 0)
        taken  = result.get("elapsed_s", 0)
        self._last_output_path = result.get("output_path")

        self._progress_bar.set(1.0)

        # stat cells
        self._rc_orig .configure(text=f"{orig:.2f} MB")
        self._rc_comp .configure(text=f"{comp:.2f} MB")
        self._rc_time .configure(text=_fmt_time(taken))

        saved_mb = orig - comp
        if pct >= 20:
            color = "#4caf50"
        elif pct >= 5:
            color = "#f0a500"
        else:
            color = "#e05252"

        self._rc_saved.configure(
            text=f"{saved_mb:.2f} MB\n−{pct:.1f}%",
            text_color=color,
        )

        # finished-at timestamp
        finished_at = time.strftime("%H:%M:%S")
        self._rc_finished.configure(text=f"Finished at {finished_at}")

        self._status_label.configure(text="✅  Done", text_color="#4caf50")

        # final stats bar
        self._stat_pct.configure(
            text="100%", text_color="#4caf50",
            font=ctk.CTkFont(size=13, weight="bold"),
        )
        self._stat_elapsed.configure(text=f"Elapsed: {_fmt_time(taken)}")
        self._stat_eta.configure(text="ETA: Done")
        self._stat_speed.configure(text=f"Saved: −{pct:.1f}%")

        self._result_card.grid()

    def show_audio_result(self, result: dict):
        """Show result card for an audio extraction job."""
        fmt      = result.get("fmt", "audio").upper()
        size_mb  = result.get("file_size_mb", 0)
        taken    = result.get("elapsed_s", 0)
        self._last_output_path = result.get("output_path")

        self._progress_bar.set(1.0)

        self._rc_orig .configure(text=f"{fmt}\nAudio")
        self._rc_comp .configure(text=f"{size_mb:.2f} MB\nOutput")
        self._rc_saved.configure(text="✅\nExtracted", text_color="#4caf50")
        self._rc_time .configure(text=_fmt_time(taken))

        finished_at = time.strftime("%H:%M:%S")
        self._rc_finished.configure(text=f"Finished at {finished_at}")

        self._status_label.configure(text="✅  Audio extracted", text_color="#4caf50")

        self._stat_pct.configure(
            text="100%", text_color="#4caf50",
            font=ctk.CTkFont(size=13, weight="bold"),
        )
        self._stat_elapsed.configure(text=f"Elapsed: {_fmt_time(taken)}")
        self._stat_eta.configure(text="ETA: Done")
        self._stat_speed.configure(text=f"Size: {size_mb:.1f} MB")

        self._result_card.grid()

    def show_error(self, message: str):        self._status_label.configure(
            text=f"❌  Error: {message[:80]}", text_color="#e05252"
        )

    def show_batch_complete(self, total: int):
        self._job_counter.configure(text=f"All {total} job(s) complete")
        self._status_label.configure(text="✅  Batch complete", text_color="#4caf50")

    def reset(self):
        """Clear log, hide result card, reset all indicators."""
        self._log_box.configure(state="normal")
        self._log_box.delete("1.0", "end")
        self._log_box.configure(state="disabled")
        self._progress_bar.set(0)
        self._status_label.configure(text="● Ready", text_color="gray")
        self._job_counter.configure(text="")
        self._reset_stats()
        self._result_card.grid_remove()
        self._last_output_path = None

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _reset_stats(self):
        self._stat_pct    .configure(text="—",          text_color="gray",
                                     font=ctk.CTkFont(size=11))
        self._stat_elapsed.configure(text="Elapsed: —", text_color=("black","white"))
        self._stat_eta    .configure(text="ETA: —",     text_color=("black","white"))
        self._stat_speed  .configure(text="Speed: —",   text_color=("black","white"))

    def _open_output_folder(self):
        path = self._last_output_path
        if not path:
            return
        folder = os.path.dirname(os.path.abspath(path))
        if sys.platform == "win32":
            os.startfile(folder)
        elif sys.platform == "darwin":
            subprocess.Popen(["open", folder])
        else:
            subprocess.Popen(["xdg-open", folder])
