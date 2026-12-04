"""
ui/file_panel.py
FilePanel — lets the user select one or more input videos and
configures the output paths (auto-named, with optional folder override).
"""

import os
from tkinter import filedialog
from typing import Callable, List, Optional

import customtkinter as ctk

VIDEO_TYPES = [
    ("Video files", "*.mp4 *.mov *.avi *.mkv *.webm *.m4v *.flv *.wmv"),
    ("All files", "*.*"),
]


class FilePanel(ctk.CTkFrame):
    def __init__(self, master, on_files_changed: Optional[Callable] = None, **kwargs):
        super().__init__(master, **kwargs)
        self._on_files_changed = on_files_changed
        self._input_paths: List[str] = []
        self._output_dir_override: Optional[str] = None

        self._build_ui()

    # ------------------------------------------------------------------
    # UI construction
    # ------------------------------------------------------------------

    def _build_ui(self):
        self.grid_columnconfigure(0, weight=1)

        # --- section label ---
        ctk.CTkLabel(
            self,
            text="📁  Input Files",
            font=ctk.CTkFont(size=14, weight="bold"),
            anchor="w",
        ).grid(row=0, column=0, columnspan=2, padx=12, pady=(12, 4), sticky="ew")

        # --- Select button ---
        self._btn_select = ctk.CTkButton(
            self,
            text="➕  Select Video(s)",
            command=self._select_files,
            height=36,
        )
        self._btn_select.grid(row=1, column=0, padx=12, pady=(0, 6), sticky="ew")

        # --- Clear button ---
        self._btn_clear = ctk.CTkButton(
            self,
            text="🗑  Clear",
            command=self._clear,
            fg_color="transparent",
            border_width=1,
            height=36,
            width=80,
        )
        self._btn_clear.grid(row=1, column=1, padx=(0, 12), pady=(0, 6), sticky="e")

        # --- File list scrollable frame ---
        self._list_frame = ctk.CTkScrollableFrame(self, height=120, label_text="")
        self._list_frame.grid(
            row=2, column=0, columnspan=2, padx=12, pady=(0, 6), sticky="ew"
        )
        self._list_frame.grid_columnconfigure(0, weight=1)

        self._empty_label = ctk.CTkLabel(
            self._list_frame,
            text="No files selected",
            text_color="gray",
            font=ctk.CTkFont(size=12),
        )
        self._empty_label.grid(row=0, column=0, pady=8)

        # --- Output folder section ---
        ctk.CTkLabel(
            self,
            text="💾  Output Folder",
            font=ctk.CTkFont(size=14, weight="bold"),
            anchor="w",
        ).grid(row=3, column=0, columnspan=2, padx=12, pady=(8, 4), sticky="ew")

        self._output_dir_label = ctk.CTkLabel(
            self,
            text="Same folder as input (default)",
            text_color="gray",
            font=ctk.CTkFont(size=11),
            anchor="w",
            wraplength=260,
        )
        self._output_dir_label.grid(
            row=4, column=0, columnspan=2, padx=12, pady=(0, 4), sticky="ew"
        )

        self._btn_output = ctk.CTkButton(
            self,
            text="📂  Change Output Folder",
            command=self._change_output_folder,
            fg_color="transparent",
            border_width=1,
            height=32,
        )
        self._btn_output.grid(
            row=5, column=0, columnspan=2, padx=12, pady=(0, 12), sticky="ew"
        )

    # ------------------------------------------------------------------
    # Event handlers
    # ------------------------------------------------------------------

    def _select_files(self):
        paths = filedialog.askopenfilenames(
            title="Select video file(s)",
            filetypes=VIDEO_TYPES,
        )
        if not paths:
            return
        # Merge with existing list (avoid duplicates)
        for p in paths:
            if p not in self._input_paths:
                self._input_paths.append(p)
        self._refresh_list()
        if self._on_files_changed:
            self._on_files_changed(self._input_paths)

    def _clear(self):
        self._input_paths.clear()
        self._output_dir_override = None
        self._output_dir_label.configure(
            text="Same folder as input (default)", text_color="gray"
        )
        self._refresh_list()
        if self._on_files_changed:
            self._on_files_changed([])

    def _change_output_folder(self):
        folder = filedialog.askdirectory(title="Select output folder")
        if folder:
            self._output_dir_override = folder
            self._output_dir_label.configure(
                text=folder, text_color=("black", "white")
            )

    def _remove_file(self, path: str):
        if path in self._input_paths:
            self._input_paths.remove(path)
        self._refresh_list()
        if self._on_files_changed:
            self._on_files_changed(self._input_paths)

    # ------------------------------------------------------------------
    # UI helpers
    # ------------------------------------------------------------------

    def _refresh_list(self):
        # Clear existing widgets
        for widget in self._list_frame.winfo_children():
            widget.destroy()

        if not self._input_paths:
            self._empty_label = ctk.CTkLabel(
                self._list_frame,
                text="No files selected",
                text_color="gray",
                font=ctk.CTkFont(size=12),
            )
            self._empty_label.grid(row=0, column=0, pady=8)
            return

        for i, path in enumerate(self._input_paths):
            row_frame = ctk.CTkFrame(self._list_frame, fg_color="transparent")
            row_frame.grid(row=i, column=0, sticky="ew", pady=2)
            row_frame.grid_columnconfigure(0, weight=1)

            name = os.path.basename(path)
            ctk.CTkLabel(
                row_frame,
                text=f"🎬  {name}",
                font=ctk.CTkFont(size=11),
                anchor="w",
                wraplength=220,
            ).grid(row=0, column=0, sticky="ew", padx=(4, 2))

            path_captured = path  # closure capture
            ctk.CTkButton(
                row_frame,
                text="✕",
                width=28,
                height=22,
                fg_color="transparent",
                hover_color=("red", "#8B0000"),
                command=lambda p=path_captured: self._remove_file(p),
            ).grid(row=0, column=1, padx=(2, 0))

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def get_jobs(self, mode: str = "compress", audio_fmt: str = "mp3") -> List[dict]:
        """
        Return list of job dicts.
        mode:      'compress' or 'audio'
        audio_fmt: 'mp3', 'aac', 'wav', 'flac'  (used when mode=='audio')
        """
        jobs = []
        ext_map = {"mp3": ".mp3", "aac": ".aac", "wav": ".wav", "flac": ".flac"}
        for path in self._input_paths:
            out_dir = self._output_dir_override or os.path.dirname(path)
            base = os.path.splitext(os.path.basename(path))[0]

            if mode == "audio":
                ext = ext_map.get(audio_fmt.lower(), ".mp3")
                output_path = os.path.join(out_dir, f"{base}_audio{ext}")
                jobs.append({
                    "input_path":  path,
                    "output_path": output_path,
                    "mode":        "audio",
                })
            else:
                output_path = os.path.join(out_dir, f"{base}_compressed.mp4")
                jobs.append({
                    "input_path":  path,
                    "output_path": output_path,
                    "mode":        "compress",
                })
        return jobs

    def has_files(self) -> bool:
        return len(self._input_paths) > 0

    def set_enabled(self, enabled: bool):
        state = "normal" if enabled else "disabled"
        self._btn_select.configure(state=state)
        self._btn_clear.configure(state=state)
        self._btn_output.configure(state=state)
