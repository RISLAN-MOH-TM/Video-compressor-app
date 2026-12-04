"""
ui/progress_panel.py
ProgressPanel — scrollable log, animated progress bar, job counter,
and result card with color-coded size reduction.
"""

import os
import subprocess
import sys
from typing import Optional

import customtkinter as ctk


class ProgressPanel(ctk.CTkFrame):
    def __init__(self, master, **kwargs):
        super().__init__(master, **kwargs)
        self._last_output_path: Optional[str] = None
        self._build_ui()

    # ------------------------------------------------------------------
    # UI construction
    # ------------------------------------------------------------------

    def _build_ui(self):
        self.grid_rowconfigure(1, weight=1)
        self.grid_columnconfigure(0, weight=1)

        # --- header + job counter ---
        header_frame = ctk.CTkFrame(self, fg_color="transparent")
        header_frame.grid(row=0, column=0, padx=12, pady=(12, 4), sticky="ew")
        header_frame.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            header_frame,
            text="📋  Compression Log",
            font=ctk.CTkFont(size=14, weight="bold"),
            anchor="w",
        ).grid(row=0, column=0, sticky="w")

        self._job_counter_label = ctk.CTkLabel(
            header_frame,
            text="",
            font=ctk.CTkFont(size=12),
            text_color="gray",
            anchor="e",
        )
        self._job_counter_label.grid(row=0, column=1, sticky="e")

        # --- log textbox ---
        self._log_box = ctk.CTkTextbox(
            self,
            state="disabled",
            font=ctk.CTkFont(family="Consolas", size=11),
            wrap="word",
        )
        self._log_box.grid(row=1, column=0, padx=12, pady=(0, 6), sticky="nsew")

        # --- status label ---
        self._status_label = ctk.CTkLabel(
            self,
            text="● Ready",
            font=ctk.CTkFont(size=12),
            text_color="gray",
            anchor="w",
        )
        self._status_label.grid(row=2, column=0, padx=12, pady=(0, 2), sticky="ew")

        # --- progress bar ---
        self._progress_bar = ctk.CTkProgressBar(self, mode="indeterminate")
        self._progress_bar.grid(row=3, column=0, padx=12, pady=(0, 10), sticky="ew")
        self._progress_bar.set(0)

        # --- result card (hidden by default) ---
        self._result_card = ctk.CTkFrame(self, corner_radius=8)
        self._result_card.grid(row=4, column=0, padx=12, pady=(0, 12), sticky="ew")
        self._result_card.grid_columnconfigure((0, 1, 2), weight=1)
        self._result_card.grid_remove()  # hidden initially

        # Row 0: title
        ctk.CTkLabel(
            self._result_card,
            text="✅  Compression Result",
            font=ctk.CTkFont(size=13, weight="bold"),
        ).grid(row=0, column=0, columnspan=3, pady=(10, 6))

        # Row 1: stats
        self._orig_label = ctk.CTkLabel(
            self._result_card, text="", font=ctk.CTkFont(size=12)
        )
        self._orig_label.grid(row=1, column=0, padx=8, pady=4)

        self._comp_label = ctk.CTkLabel(
            self._result_card, text="", font=ctk.CTkFont(size=12)
        )
        self._comp_label.grid(row=1, column=1, padx=8, pady=4)

        self._reduction_label = ctk.CTkLabel(
            self._result_card, text="", font=ctk.CTkFont(size=14, weight="bold")
        )
        self._reduction_label.grid(row=1, column=2, padx=8, pady=4)

        # Row 2: open folder button
        self._open_folder_btn = ctk.CTkButton(
            self._result_card,
            text="📂  Open Output Folder",
            command=self._open_output_folder,
            height=32,
        )
        self._open_folder_btn.grid(
            row=2, column=0, columnspan=3, padx=16, pady=(4, 12), sticky="ew"
        )

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def log(self, message: str):
        """Append a line to the log box and auto-scroll."""
        self._log_box.configure(state="normal")
        self._log_box.insert("end", message + "\n")
        self._log_box.configure(state="disabled")
        self._log_box.see("end")

    def start_progress(self, job_index: int = 0, total: int = 1):
        """Start the indeterminate progress bar and update status."""
        if total > 1:
            self._job_counter_label.configure(
                text=f"Job {job_index + 1} of {total}"
            )
        else:
            self._job_counter_label.configure(text="")

        self._status_label.configure(text="⏳  Compressing…", text_color="#f0a500")
        self._progress_bar.start()
        self._result_card.grid_remove()

    def stop_progress(self):
        """Stop the progress bar."""
        self._progress_bar.stop()
        self._progress_bar.set(0)

    def show_result(self, result: dict, output_path: Optional[str] = None):
        """
        Show the result card with size stats.

        Args:
            result:      dict with original_size_mb, compressed_size_mb, reduction_pct
            output_path: path to the compressed file (for Open Folder button)
        """
        orig = result.get("original_size_mb", 0)
        comp = result.get("compressed_size_mb", 0)
        pct = result.get("reduction_pct", 0)
        self._last_output_path = output_path or result.get("output_path")

        self._orig_label.configure(text=f"Original\n{orig:.2f} MB")
        self._comp_label.configure(text=f"Compressed\n{comp:.2f} MB")

        # Color-code the reduction
        if pct >= 20:
            color = "#4caf50"   # green
        elif pct >= 5:
            color = "#f0a500"   # yellow/amber
        else:
            color = "#e05252"   # red

        self._reduction_label.configure(
            text=f"−{pct:.1f}%\nreduced",
            text_color=color,
        )

        self._status_label.configure(text="✅  Done", text_color="#4caf50")
        self._result_card.grid()

    def show_error(self, message: str):
        """Mark status as error."""
        self._status_label.configure(
            text=f"❌  Error: {message[:60]}", text_color="#e05252"
        )

    def show_batch_complete(self, total: int):
        self._job_counter_label.configure(text=f"All {total} job(s) complete")
        self._status_label.configure(text="✅  Batch complete", text_color="#4caf50")

    def reset(self):
        """Clear the log and hide the result card."""
        self._log_box.configure(state="normal")
        self._log_box.delete("1.0", "end")
        self._log_box.configure(state="disabled")
        self._progress_bar.stop()
        self._progress_bar.set(0)
        self._status_label.configure(text="● Ready", text_color="gray")
        self._job_counter_label.configure(text="")
        self._result_card.grid_remove()
        self._last_output_path = None

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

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
