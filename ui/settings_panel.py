"""
ui/settings_panel.py
SettingsPanel — mode toggle (Compress Video / Extract Audio),
quality presets + bitrate for video, format + quality for audio.
"""

from typing import Optional

import customtkinter as ctk

# ── Video presets ─────────────────────────────────────────────────────────
VIDEO_PRESETS = [
    ("🎬  High (3000k)",     "3000"),
    ("⚖️  Balanced (1500k)", "1500"),
    ("📦  Small (800k)",     "800"),
]
BITRATE_MIN = 100
BITRATE_MAX = 10_000

# ── Audio formats + their quality options ─────────────────────────────────
AUDIO_FORMATS   = ["MP3", "AAC", "WAV", "FLAC"]
AUDIO_QUALITIES = {
    # label → bitrate string passed to moviepy (wav/flac ignore it)
    "MP3":  [("320k – High",    "320k"),
             ("192k – Standard","192k"),
             ("128k – Small",   "128k")],
    "AAC":  [("256k – High",    "256k"),
             ("192k – Standard","192k"),
             ("128k – Small",   "128k")],
    "WAV":  [("Lossless (PCM)", "")],
    "FLAC": [("Lossless",       "")],
}


class SettingsPanel(ctk.CTkFrame):
    def __init__(self, master, on_mode_changed=None, **kwargs):
        super().__init__(master, **kwargs)
        self._duration_sec: float  = 0.0
        self._active_preset: Optional[str] = None
        self._mode: str = "compress"
        self._on_mode_changed = on_mode_changed

        self._build_ui()
        self._apply_preset("1500")            # default video preset

    # ------------------------------------------------------------------
    # Construction
    # ------------------------------------------------------------------

    def _build_ui(self):
        self.grid_columnconfigure(0, weight=1)

        # ── Mode toggle ───────────────────────────────────────────────
        ctk.CTkLabel(
            self,
            text="🛠️  Mode",
            font=ctk.CTkFont(size=14, weight="bold"),
            anchor="w",
        ).grid(row=0, column=0, padx=12, pady=(12, 6), sticky="ew")

        mode_frame = ctk.CTkFrame(self, fg_color="transparent")
        mode_frame.grid(row=1, column=0, padx=12, pady=(0, 10), sticky="ew")
        mode_frame.grid_columnconfigure((0, 1), weight=1)

        self._btn_compress = ctk.CTkButton(
            mode_frame,
            text="🎬  Compress Video",
            height=36,
            font=ctk.CTkFont(size=12, weight="bold"),
            command=lambda: self._set_mode("compress"),
        )
        self._btn_compress.grid(row=0, column=0, padx=(0, 4), sticky="ew")

        self._btn_audio = ctk.CTkButton(
            mode_frame,
            text="🎵  Extract Audio",
            height=36,
            font=ctk.CTkFont(size=12, weight="bold"),
            command=lambda: self._set_mode("audio"),
        )
        self._btn_audio.grid(row=0, column=1, padx=(4, 0), sticky="ew")

        # ── Video settings (shown in compress mode) ───────────────────
        self._video_frame = ctk.CTkFrame(self, fg_color="transparent")
        self._video_frame.grid(row=2, column=0, sticky="ew")
        self._video_frame.grid_columnconfigure(0, weight=1)
        self._build_video_section(self._video_frame)

        # ── Audio settings (shown in audio mode) ──────────────────────
        self._audio_frame = ctk.CTkFrame(self, fg_color="transparent")
        self._audio_frame.grid(row=2, column=0, sticky="ew")
        self._audio_frame.grid_columnconfigure(0, weight=1)
        self._build_audio_section(self._audio_frame)
        self._audio_frame.grid_remove()      # hidden by default

        # Update mode button highlights
        self._refresh_mode_buttons()

    # ── Video section ─────────────────────────────────────────────────

    def _build_video_section(self, parent):
        parent.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            parent,
            text="⚙️  Quality Settings",
            font=ctk.CTkFont(size=13, weight="bold"),
            anchor="w",
        ).grid(row=0, column=0, padx=12, pady=(4, 6), sticky="ew")

        # Preset buttons
        preset_frame = ctk.CTkFrame(parent, fg_color="transparent")
        preset_frame.grid(row=1, column=0, padx=12, pady=(0, 8), sticky="ew")
        preset_frame.grid_columnconfigure((0, 1, 2), weight=1)

        self._preset_buttons: dict[str, ctk.CTkButton] = {}
        for col, (label, value) in enumerate(VIDEO_PRESETS):
            btn = ctk.CTkButton(
                preset_frame,
                text=label,
                height=34,
                font=ctk.CTkFont(size=11),
                command=lambda v=value: self._apply_preset(v),
            )
            btn.grid(row=0, column=col, padx=3, sticky="ew")
            self._preset_buttons[value] = btn

        # Custom bitrate
        custom_frame = ctk.CTkFrame(parent, fg_color="transparent")
        custom_frame.grid(row=2, column=0, padx=12, pady=(0, 4), sticky="ew")
        custom_frame.grid_columnconfigure(1, weight=1)

        ctk.CTkLabel(
            custom_frame, text="Custom bitrate:", font=ctk.CTkFont(size=12)
        ).grid(row=0, column=0, padx=(0, 8), sticky="w")

        self._bitrate_var = ctk.StringVar(value="1500")
        self._bitrate_entry = ctk.CTkEntry(
            custom_frame, textvariable=self._bitrate_var,
            width=90, placeholder_text="e.g. 1500",
        )
        self._bitrate_entry.grid(row=0, column=1, sticky="w")
        self._bitrate_var.trace_add("write", self._on_bitrate_changed)

        ctk.CTkLabel(
            custom_frame,
            text="k  (100 – 10 000)",
            font=ctk.CTkFont(size=11), text_color="gray",
        ).grid(row=0, column=2, padx=(6, 0), sticky="w")

        self._validation_label = ctk.CTkLabel(
            parent, text="", text_color="#e05252",
            font=ctk.CTkFont(size=11), anchor="w",
        )
        self._validation_label.grid(row=3, column=0, padx=12, pady=(0, 2), sticky="ew")

        self._est_label = ctk.CTkLabel(
            parent, text="Estimated output size: —",
            font=ctk.CTkFont(size=12), text_color="gray", anchor="w",
        )
        self._est_label.grid(row=4, column=0, padx=12, pady=(0, 12), sticky="ew")

    # ── Audio section ─────────────────────────────────────────────────

    def _build_audio_section(self, parent):
        parent.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            parent,
            text="🎵  Audio Settings",
            font=ctk.CTkFont(size=13, weight="bold"),
            anchor="w",
        ).grid(row=0, column=0, padx=12, pady=(4, 8), sticky="ew")

        # Format row
        fmt_frame = ctk.CTkFrame(parent, fg_color="transparent")
        fmt_frame.grid(row=1, column=0, padx=12, pady=(0, 8), sticky="ew")
        fmt_frame.grid_columnconfigure((0, 1, 2, 3), weight=1)

        self._fmt_buttons: dict[str, ctk.CTkButton] = {}
        for col, fmt in enumerate(AUDIO_FORMATS):
            btn = ctk.CTkButton(
                fmt_frame,
                text=fmt,
                height=34,
                font=ctk.CTkFont(size=12, weight="bold"),
                command=lambda f=fmt: self._set_audio_fmt(f),
            )
            btn.grid(row=0, column=col, padx=3, sticky="ew")
            self._fmt_buttons[fmt] = btn

        # Quality dropdown
        qual_frame = ctk.CTkFrame(parent, fg_color="transparent")
        qual_frame.grid(row=2, column=0, padx=12, pady=(0, 4), sticky="ew")
        qual_frame.grid_columnconfigure(1, weight=1)

        ctk.CTkLabel(
            qual_frame, text="Quality:", font=ctk.CTkFont(size=12)
        ).grid(row=0, column=0, padx=(0, 10), sticky="w")

        self._audio_quality_var = ctk.StringVar()
        self._audio_quality_menu = ctk.CTkOptionMenu(
            qual_frame,
            variable=self._audio_quality_var,
            values=["192k – Standard"],
            height=32,
        )
        self._audio_quality_menu.grid(row=0, column=1, sticky="ew")

        # Info label
        self._audio_info_label = ctk.CTkLabel(
            parent, text="",
            font=ctk.CTkFont(size=11), text_color="gray", anchor="w",
        )
        self._audio_info_label.grid(row=3, column=0, padx=12, pady=(4, 12), sticky="ew")

        # Set default format
        self._active_audio_fmt = "MP3"
        self._set_audio_fmt("MP3")

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _set_mode(self, mode: str):
        self._mode = mode
        self._refresh_mode_buttons()
        if mode == "compress":
            self._audio_frame.grid_remove()
            self._video_frame.grid()
        else:
            self._video_frame.grid_remove()
            self._audio_frame.grid()
        if self._on_mode_changed:
            self._on_mode_changed(mode)

    def _refresh_mode_buttons(self):
        active_fg   = ("dodgerblue", "#1f6aa5")
        inactive_fg = ("gray75", "gray25")
        self._btn_compress.configure(
            fg_color=active_fg if self._mode == "compress" else inactive_fg
        )
        self._btn_audio.configure(
            fg_color=active_fg if self._mode == "audio" else inactive_fg
        )

    # ── Video helpers ──────────────────────────────────────────────────

    def _apply_preset(self, value: str):
        self._active_preset = value
        self._bitrate_var.set(value)
        self._refresh_preset_highlight()
        self._update_estimate()

    def _refresh_preset_highlight(self):
        active   = ("dodgerblue", "#1f6aa5")
        inactive = ("gray75", "gray25")
        for v, btn in self._preset_buttons.items():
            btn.configure(fg_color=active if v == self._active_preset else inactive)

    def _on_bitrate_changed(self, *_):
        raw = self._bitrate_var.get().strip()
        if raw not in self._preset_buttons:
            self._active_preset = None
            self._refresh_preset_highlight()

        if raw == "":
            self._validation_label.configure(text="")
            self._est_label.configure(text="Estimated output size: —")
            return
        if not raw.isdigit():
            self._validation_label.configure(text="⚠  Digits only")
            return
        val = int(raw)
        if not (BITRATE_MIN <= val <= BITRATE_MAX):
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
        estimated_mb = (int(raw) * 1000 * self._duration_sec) / 8 / (1024 * 1024)
        self._est_label.configure(
            text=f"Estimated output size: ~{estimated_mb:.1f} MB",
            text_color=("black", "white"),
        )

    # ── Audio helpers ──────────────────────────────────────────────────

    def _set_audio_fmt(self, fmt: str):
        self._active_audio_fmt = fmt
        # highlight selected format button
        active   = ("dodgerblue", "#1f6aa5")
        inactive = ("gray75", "gray25")
        for f, btn in self._fmt_buttons.items():
            btn.configure(fg_color=active if f == fmt else inactive)

        # Update quality dropdown
        options = [label for label, _ in AUDIO_QUALITIES[fmt]]
        self._audio_quality_menu.configure(values=options)
        self._audio_quality_var.set(options[0])

        # Info line
        if fmt in ("WAV", "FLAC"):
            info = f"{fmt} is lossless — larger file, perfect quality."
        else:
            info = f"{fmt}: lossy compression, smaller file."
        self._audio_info_label.configure(text=info)

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def get_mode(self) -> str:
        """Return 'compress' or 'audio'."""
        return self._mode

    def get_bitrate(self) -> str:
        """Return video bitrate like '1500k', or '' if invalid."""
        raw = self._bitrate_var.get().strip()
        if not raw.isdigit():
            return ""
        val = int(raw)
        if not (BITRATE_MIN <= val <= BITRATE_MAX):
            return ""
        return f"{raw}k"

    def get_audio_fmt(self) -> str:
        """Return lowercase audio format, e.g. 'mp3'."""
        return self._active_audio_fmt.lower()

    def get_audio_bitrate(self) -> str:
        """Return audio bitrate string, e.g. '192k'. Empty for lossless."""
        fmt = self._active_audio_fmt
        label = self._audio_quality_var.get()
        for lbl, br in AUDIO_QUALITIES[fmt]:
            if lbl == label:
                return br
        return ""

    def set_duration(self, seconds: float):
        self._duration_sec = seconds
        self._update_estimate()

    def set_enabled(self, enabled: bool):
        state = "normal" if enabled else "disabled"
        self._btn_compress.configure(state=state)
        self._btn_audio.configure(state=state)
        self._bitrate_entry.configure(state=state)
        for btn in self._preset_buttons.values():
            btn.configure(state=state)
        for btn in self._fmt_buttons.values():
            btn.configure(state=state)
        self._audio_quality_menu.configure(state=state)
