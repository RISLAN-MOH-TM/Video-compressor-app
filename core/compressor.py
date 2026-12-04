"""
core/compressor.py
Refactored VideoCompressor class from main.py.
Handles single-file video compression using moviepy + libx264.
"""

import os
from moviepy import VideoFileClip


class VideoCompressor:
    """Compresses a video file using libx264 and aac audio."""

    @staticmethod
    def compress(
        input_path: str,
        output_path: str,
        bitrate: str = "1500k",
        on_log=None,
    ) -> dict:
        """
        Compress a video file.

        Args:
            input_path:  Absolute path to the source video.
            output_path: Absolute path for the compressed output.
            bitrate:     Target video bitrate, e.g. "1500k".
            on_log:      Optional callback(str) for streaming log lines.

        Returns:
            dict with keys: original_size_mb, compressed_size_mb, reduction_pct

        Raises:
            FileNotFoundError: When input_path does not exist.
            ValueError:        When bitrate string is invalid.
            RuntimeError:      On any moviepy / ffmpeg error.
        """

        def log(msg: str):
            if on_log:
                on_log(msg)

        # --- validation -------------------------------------------------
        if not os.path.isfile(input_path):
            raise FileNotFoundError(f"Input file not found: {input_path}")

        bitrate = bitrate.strip()
        if not bitrate:
            raise ValueError("Bitrate must not be empty.")

        # Ensure it ends with 'k'
        if not bitrate.lower().endswith("k"):
            bitrate = bitrate + "k"

        numeric_part = bitrate[:-1]
        if not numeric_part.isdigit():
            raise ValueError(f"Invalid bitrate value: {bitrate!r}")

        # Ensure output directory exists
        out_dir = os.path.dirname(output_path)
        if out_dir and not os.path.isdir(out_dir):
            os.makedirs(out_dir, exist_ok=True)

        # --- compression ------------------------------------------------
        log(f"📂 Input:   {input_path}")
        log(f"💾 Output:  {output_path}")
        log(f"⚙️  Bitrate: {bitrate}")
        log("🔄 Loading video clip…")

        try:
            clip = VideoFileClip(input_path)
        except Exception as exc:
            raise RuntimeError(f"Failed to open video: {exc}") from exc

        duration = clip.duration
        log(f"🎞️  Duration: {duration:.1f}s  |  Resolution: {clip.size[0]}×{clip.size[1]}")
        log("🔄 Compressing… this may take a while.")

        try:
            clip.write_videofile(
                output_path,
                codec="libx264",
                bitrate=bitrate,
                audio_codec="aac",
                temp_audiofile="temp-audio.m4a",
                remove_temp=True,
                logger=None,          # suppress moviepy's own progress bar
            )
        except Exception as exc:
            clip.close()
            raise RuntimeError(f"Compression failed: {exc}") from exc

        clip.close()

        # --- results ----------------------------------------------------
        original_size_mb = os.path.getsize(input_path) / (1024 * 1024)
        compressed_size_mb = os.path.getsize(output_path) / (1024 * 1024)

        if original_size_mb > 0:
            reduction_pct = (1 - compressed_size_mb / original_size_mb) * 100
        else:
            reduction_pct = 0.0

        log("✅ Compression complete!")
        log(f"📉 Original size:   {original_size_mb:.2f} MB")
        log(f"📦 Compressed size: {compressed_size_mb:.2f} MB")
        log(f"💡 Reduction:       {reduction_pct:.1f}%")

        return {
            "original_size_mb": original_size_mb,
            "compressed_size_mb": compressed_size_mb,
            "reduction_pct": reduction_pct,
            "output_path": output_path,
        }

    @staticmethod
    def get_duration(input_path: str) -> float:
        """Return video duration in seconds, or 0 on failure."""
        try:
            clip = VideoFileClip(input_path)
            duration = clip.duration
            clip.close()
            return duration
        except Exception:
            return 0.0


# ---------------------------------------------------------------------------
# Quick CLI test
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    import sys

    if len(sys.argv) < 3:
        print("Usage: python compressor.py <input.mp4> <output.mp4> [bitrate]")
        sys.exit(1)

    inp = sys.argv[1]
    out = sys.argv[2]
    br = sys.argv[3] if len(sys.argv) > 3 else "1500k"

    result = VideoCompressor.compress(inp, out, br, on_log=print)
    print(f"\nResult dict: {result}")
