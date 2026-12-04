"""
core/compressor.py
VideoCompressor — compresses a video with libx264 + aac.
              — extracts audio from a video to mp3/aac/wav/flac.

Progress reporting works by subclassing proglog.ProgressBarLogger so we
get per-frame callbacks from moviepy/ffmpeg, then converting them to a
clean percentage + timing signal via on_progress(pct, elapsed_s, eta_s).
"""

import os
import time
from typing import Callable, Optional

from moviepy import VideoFileClip

try:
    import proglog
    _HAS_PROGLOG = True
except ImportError:
    _HAS_PROGLOG = False


# ---------------------------------------------------------------------------
# Custom progress logger
# ---------------------------------------------------------------------------

class _ProgressLogger:
    """
    Minimal drop-in for proglog that extracts frame/t progress and
    fires on_progress(pct: float, elapsed_s: float, eta_s: float).
    """

    def __init__(
        self,
        duration_s: float,
        on_progress: Callable[[float, float, float], None],
    ):
        self._duration = max(duration_s, 0.001)
        self._on_progress = on_progress
        self._start_time = time.time()
        self._last_pct = -1.0

    # proglog calls bars_callback or callback_* methods — we implement
    # the ones moviepy actually uses.

    def callback(self, **changes):
        """Called by proglog with bar state changes."""
        # Look for 't' (current time in seconds) in any bar index
        for key, val in changes.items():
            if key == "index" and isinstance(val, (int, float)):
                self._emit(float(val))
                return
        # Fallback: look for 't' directly
        t = changes.get("t") or changes.get("index")
        if t is not None:
            self._emit(float(t))

    def bars_callback(self, bar, attr, value, old_value=None):
        """moviepy calls this per bar update."""
        if attr == "index" and bar in ("t", "chunk"):
            self._emit(float(value))

    def _emit(self, current_s: float):
        pct = min(current_s / self._duration * 100.0, 99.9)
        if pct - self._last_pct < 0.5:   # throttle to 0.5% steps
            return
        self._last_pct = pct
        elapsed = time.time() - self._start_time
        eta = (elapsed / pct * (100.0 - pct)) if pct > 0 else 0.0
        self._on_progress(pct, elapsed, eta)

    # proglog interface stubs (must exist so moviepy doesn't crash)
    def __enter__(self): return self
    def __exit__(self, *a): pass
    def iter_bar(self, **kwargs): return iter([])
    def print_progress(self): pass


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

class VideoCompressor:
    """Compresses a video file using libx264 and aac audio."""

    @staticmethod
    def compress(
        input_path: str,
        output_path: str,
        bitrate: str = "1500k",
        on_log: Optional[Callable[[str], None]] = None,
        on_progress: Optional[Callable[[float, float, float], None]] = None,
    ) -> dict:
        """
        Compress a video file.

        Args:
            input_path:   Absolute path to the source video.
            output_path:  Absolute path for the compressed output.
            bitrate:      Target video bitrate, e.g. "1500k".
            on_log:       Optional callback(str) for log lines.
            on_progress:  Optional callback(pct, elapsed_s, eta_s).
                          pct is 0–100, elapsed and eta are seconds.

        Returns:
            dict: original_size_mb, compressed_size_mb, reduction_pct, output_path

        Raises:
            FileNotFoundError, ValueError, RuntimeError
        """

        def log(msg: str):
            if on_log:
                on_log(msg)

        # ── validation ────────────────────────────────────────────────
        if not os.path.isfile(input_path):
            raise FileNotFoundError(f"Input file not found: {input_path}")

        bitrate = bitrate.strip()
        if not bitrate:
            raise ValueError("Bitrate must not be empty.")
        if not bitrate.lower().endswith("k"):
            bitrate += "k"
        if not bitrate[:-1].isdigit():
            raise ValueError(f"Invalid bitrate value: {bitrate!r}")

        out_dir = os.path.dirname(output_path)
        if out_dir and not os.path.isdir(out_dir):
            os.makedirs(out_dir, exist_ok=True)

        # ── load clip ─────────────────────────────────────────────────
        log(f"📂 Input:    {input_path}")
        log(f"💾 Output:   {output_path}")
        log(f"⚙️  Bitrate:  {bitrate}")
        log("🔄 Loading video clip…")

        try:
            clip = VideoFileClip(input_path)
        except Exception as exc:
            raise RuntimeError(f"Failed to open video: {exc}") from exc

        duration = clip.duration
        w, h = clip.size
        log(f"🎞️  Duration: {_fmt_time(duration)}  |  Resolution: {w}×{h}")
        log("🔄 Compressing… please wait.")

        # ── build logger ──────────────────────────────────────────────
        if on_progress and _HAS_PROGLOG:
            prog_logger = _ProgressLogger(duration, on_progress)
        else:
            prog_logger = None

        # ── compress ──────────────────────────────────────────────────
        start = time.time()
        try:
            clip.write_videofile(
                output_path,
                codec="libx264",
                bitrate=bitrate,
                audio_codec="aac",
                temp_audiofile="temp-audio.m4a",
                remove_temp=True,
                logger=prog_logger,
            )
        except Exception as exc:
            clip.close()
            raise RuntimeError(f"Compression failed: {exc}") from exc

        elapsed = time.time() - start
        clip.close()

        # Fire 100% at the end
        if on_progress:
            on_progress(100.0, elapsed, 0.0)

        # ── results ───────────────────────────────────────────────────
        original_size_mb   = os.path.getsize(input_path)  / (1024 * 1024)
        compressed_size_mb = os.path.getsize(output_path) / (1024 * 1024)
        reduction_pct = (
            (1 - compressed_size_mb / original_size_mb) * 100
            if original_size_mb > 0 else 0.0
        )

        log("✅ Compression complete!")
        log(f"⏱️  Time taken:      {_fmt_time(elapsed)}")
        log(f"📉 Original size:   {original_size_mb:.2f} MB")
        log(f"📦 Compressed size: {compressed_size_mb:.2f} MB")
        log(f"💡 Reduction:       {reduction_pct:.1f}%")

        return {
            "original_size_mb":   original_size_mb,
            "compressed_size_mb": compressed_size_mb,
            "reduction_pct":      reduction_pct,
            "output_path":        output_path,
            "elapsed_s":          elapsed,
        }

    @staticmethod
    def get_duration(input_path: str) -> float:
        """Return video duration in seconds, or 0 on failure."""
        try:
            clip = VideoFileClip(input_path)
            d = clip.duration
            clip.close()
            return d
        except Exception:
            return 0.0


def _fmt_time(seconds: float) -> str:
    """Format seconds as m:ss or h:mm:ss."""
    seconds = int(seconds)
    h, rem = divmod(seconds, 3600)
    m, s = divmod(rem, 60)
    if h:
        return f"{h}:{m:02d}:{s:02d}"
    return f"{m}:{s:02d}"


# Audio format → (moviepy codec name, file extension)
AUDIO_FORMATS = {
    "mp3":  ("mp3",    ".mp3"),
    "aac":  ("aac",    ".aac"),
    "wav":  ("pcm_s16le", ".wav"),
    "flac": ("flac",   ".flac"),
}


class AudioExtractor:
    """Extracts the audio track from a video file."""

    @staticmethod
    def extract(
        input_path: str,
        output_path: str,
        fmt: str = "mp3",
        audio_bitrate: str = "192k",
        on_log: Optional[Callable[[str], None]] = None,
        on_progress: Optional[Callable[[float, float, float], None]] = None,
    ) -> dict:
        """
        Extract audio from a video file.

        Args:
            input_path:    Absolute path to the source video.
            output_path:   Absolute path for the audio output.
            fmt:           One of 'mp3', 'aac', 'wav', 'flac'.
            audio_bitrate: Bitrate for lossy formats, e.g. '192k'.
                           Ignored for wav/flac (lossless).
            on_log:        Optional callback(str).
            on_progress:   Optional callback(pct, elapsed_s, eta_s).

        Returns:
            dict: input_path, output_path, fmt, elapsed_s, file_size_mb

        Raises:
            FileNotFoundError, ValueError, RuntimeError
        """

        def log(msg: str):
            if on_log:
                on_log(msg)

        # ── validation ────────────────────────────────────────────────
        if not os.path.isfile(input_path):
            raise FileNotFoundError(f"Input file not found: {input_path}")

        fmt = fmt.lower().strip()
        if fmt not in AUDIO_FORMATS:
            raise ValueError(
                f"Unsupported format '{fmt}'. Choose from: "
                + ", ".join(AUDIO_FORMATS)
            )

        codec, ext = AUDIO_FORMATS[fmt]

        # Ensure correct extension on output path
        base, _ = os.path.splitext(output_path)
        output_path = base + ext

        out_dir = os.path.dirname(output_path)
        if out_dir and not os.path.isdir(out_dir):
            os.makedirs(out_dir, exist_ok=True)

        # ── load clip ─────────────────────────────────────────────────
        log(f"📂 Input:   {input_path}")
        log(f"💾 Output:  {output_path}")
        log(f"🎵 Format:  {fmt.upper()}  |  Codec: {codec}")
        if fmt in ("mp3", "aac"):
            log(f"⚙️  Bitrate: {audio_bitrate}")
        log("🔄 Loading video clip…")

        try:
            clip = VideoFileClip(input_path)
        except Exception as exc:
            raise RuntimeError(f"Failed to open video: {exc}") from exc

        if clip.audio is None:
            clip.close()
            raise RuntimeError("This video has no audio track.")

        duration = clip.duration
        log(f"🎞️  Duration: {_fmt_time(duration)}  |  Resolution: {clip.size[0]}×{clip.size[1]}")
        log("🔄 Extracting audio… please wait.")

        # ── progress (time-based) ─────────────────────────────────────
        # moviepy audio write doesn't expose per-chunk progress so we
        # simulate it with a background timer thread.
        start = time.time()
        _stop_timer = [False]

        def _timer():
            while not _stop_timer[0]:
                elapsed = time.time() - start
                if duration > 0 and on_progress:
                    pct = min(elapsed / (duration * 0.4) * 100, 95.0)
                    eta = max((duration * 0.4) - elapsed, 0)
                    on_progress(pct, elapsed, eta)
                time.sleep(0.3)

        import threading
        timer_thread = threading.Thread(target=_timer, daemon=True)
        timer_thread.start()

        # ── extract ───────────────────────────────────────────────────
        try:
            write_kw = dict(logger=None)
            if fmt in ("mp3", "aac"):
                write_kw["bitrate"] = audio_bitrate

            clip.audio.write_audiofile(output_path, codec=codec, **write_kw)
        except Exception as exc:
            _stop_timer[0] = True
            clip.close()
            raise RuntimeError(f"Audio extraction failed: {exc}") from exc

        _stop_timer[0] = True
        elapsed = time.time() - start
        clip.close()

        if on_progress:
            on_progress(100.0, elapsed, 0.0)

        # ── results ───────────────────────────────────────────────────
        file_size_mb = os.path.getsize(output_path) / (1024 * 1024)

        log("✅ Audio extraction complete!")
        log(f"⏱️  Time taken:   {_fmt_time(elapsed)}")
        log(f"📦 Output size:  {file_size_mb:.2f} MB")
        log(f"📁 Saved to:     {output_path}")

        return {
            "input_path":   input_path,
            "output_path":  output_path,
            "fmt":          fmt,
            "elapsed_s":    elapsed,
            "file_size_mb": file_size_mb,
        }


# ---------------------------------------------------------------------------
if __name__ == "__main__":
    import sys

    if len(sys.argv) < 3:
        print("Usage: python compressor.py <input> <output> [bitrate]")
        sys.exit(1)

    def _prog(pct, elapsed, eta):
        print(f"\r  {pct:5.1f}%  elapsed {_fmt_time(elapsed)}  eta {_fmt_time(eta)}", end="", flush=True)

    result = VideoCompressor.compress(
        sys.argv[1], sys.argv[2],
        sys.argv[3] if len(sys.argv) > 3 else "1500k",
        on_log=print,
        on_progress=_prog,
    )
    print(f"\nResult: {result}")
