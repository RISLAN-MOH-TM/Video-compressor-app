"""
ui/settings_panel.py
SettingsPanel — quality presets, custom bitrate entry, estimated output size.
"""

from typing import Optional

import customtkinter as ctk

PRESETS = [
    ("🎬  High (3000k)", "3000"),
    ("⚖️  Balanced (1500k)", "1500"),
    ("📦  Small (800k)", "800"),
]

BITRATE_MIN = 100
BITRATE_MAX = 10000


class SettingsPanel(ctk.CTkFrame):
    def __init__(self, master, **kwargs):
        super().__init__(master, **kwargs)
        self._duration_sec: float = 0.0
        self._active_preset: Optional[str] = None  # preset bitrate value string

        self._build_ui()
        # Default to Balanced
        self._apply_preset("1500")

    # ------------------------------------------------------------------
    # UI construction
    # ------------------------------------------------------------------

    def _build_ui(self):
        self.grid_columnconfigure(0, weight=1)

        # --- section label ---
        ctk.CTkLabel(
            self,
            text="⚙️  Quality Settings",
            font=ctk.CTkFont(size=14, weight="bold"),
            anchor="w",
        ).grid(row=0, column=0, padx=12, pady=(12, 8), sticky="ew")

        # --- preset buttons ---
        preset_frame = ctk.CTkFrame(self, fg_color="transparent")
        preset_frame.grid(row=1, column=0, padx=12, pady=(0, 10), sticky="ew")
        preset_frame.grid_columnconfigure((0, 1, 2), weight=1)

        self._preset_buttons: dict[str, ctk.CTkButton] = {}
        for col, (label, value) in enumerate(PRESETS):
            btn = ctk.CTkButton(
                preset_frame,
                text=label,
                height=34,
                font=ctk.CTkFont(size=11),
                command=lambda v=value: self._apply_preset(v),
            )
            btn.grid(row=0, column=col, padx=3, sticky="ew")
            self._preset_buttons[value] = btn

        # --- custom bitrate row ---
        custom_frame = ctk.CTkFrame(self, fg_color="transparent")
        custom_frame.grid(row=2, column=0, padx=12, pady=(0, 6), sticky="ew")
        custom_frame.grid_columnconfigure(1, weight=1)

        ctk.CTkLabel(
            custom_frame,
            text="Custom bitrate:",
            font=ctk.CTkFont(size=12),
        ).grid(row=0, column=0, padx=(0, 8), sticky="w")

        self._bitrate_var = ctk.StringVar(value="1500")
        self._bitrate_entry = ctk.CTkEntry(
            custom_frame,
            textvariable=self._bitrate_var,
            width=90,
            placeholder_text="e.g. 1500",
        )
        self._bitrate_entry.grid(row=0, column=1, sticky="w")
        self._bitrate_var.trace_add("write", self._on_bitrate_changed)

        ctk.CTkLabel(
            custom_frame,
            text="k  (100 – 10 000)",
            font=ctk.CTkFont(size=11),
            text_color="gray",
        ).grid(row=0, column=2, padx=(6, 0), sticky="w")

        # --- validation message ---
        self._validation_label = ctk.CTkLabel(
            self,
            text="",
            text_color="#e05252",
            font=ctk.CTkFont(size=11),
            anchor="w",
        )
        self._validation_label.grid(row=3, column=0, padx=12, pady=(0, 4), sticky="ew")

        # --- estimated size ---
        self._est_label = ctk.CTkLabel(
            self,
            text="Estimated output size: —",
            font=ctk.CTkFont(size=12),
            text_color="gray",
            anchor="w",
        )
        self._est_label.grid(row=4, column=0, padx=12, pady=(0, 12), sticky="ew")

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _apply_preset(self, value: str):
        self._active_preset = value
        self._bitrate_var.set(value)
        self._refresh_preset_highlight()
        self._update_estimate()

    def _refresh_preset_highlight(self):
        for v, btn in self._preset_buttons.items():
            if v == self._active_preset:
                btn.configure(fg_color=("dodgerblue", "#1f6aa5"))
            else:
                btn.configure(fg_color=("gray75", "gray25"))

    def _on_bitrate_changed(self, *_):
        raw = self._bitrate_var.get().strip()

        # Clear preset highlight if user typed a custom value
        if raw not in self._preset_buttons:
            self._active_preset = None
            self._refresh_preset_highlight()

        # Validate
        if raw == "":
            self._validation_label.configure(text="")
            self._est_label.configure(text="Estimated output size: —")
            return

        if not raw.isdigit():
            self._validation_label.configure(text="⚠  Digits only")
            return

        val = int(raw)
        if val < BITRATE_MIN or val > BITRATE_MAX:
            self._validation_label.configure(
                text=f"⚠  Enter a value between {BITRATE_MIN} and {BITRATE_MAX}"
            )
        else:
            self._validation_label.configure(text="")
            if raw in self._preset_buttons:
                self._active_preset = raw
                self._refresh_preset_highlight()

        self._update_estimate()

    def _update_estimate(self):
        raw = self._bitrate_var.get().strip()
        if not raw.isdigit() or self._duration_sec <= 0:
            self._est_label.configure(text="Estimated output size: —")
            return

        bitrate_kbps = int(raw)
        # size = (bitrate_kbps * 1000 bits/s * duration_s) / 8 bytes / 1024² MB
        estimated_mb = (bitrate_kbps * 1000 * self._duration_sec) / 8 / (1024 * 1024)
        self._est_label.configure(
            text=f"Estimated output size: ~{estimated_mb:.1f} MB",
            text_color=("black", "white"),
        )

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def get_bitrate(self) -> str:
        """Return bitrate string like '1500k'. Returns '' if invalid."""
        raw = self._bitrate_var.get().strip()
        if not raw.isdigit():
            return ""
        val = int(raw)
        if val < BITRATE_MIN or val > BITRATE_MAX:
            return ""
        return f"{raw}k"

    def set_duration(self, seconds: float):
        """Push video duration from FilePanel for size estimation."""
        self._duration_sec = seconds
        self._update_estimate()

    def set_enabled(self, enabled: bool):
        state = "normal" if enabled else "disabled"
        self._bitrate_entry.configure(state=state)
        for btn in self._preset_buttons.values():
            btn.configure(state=state)
