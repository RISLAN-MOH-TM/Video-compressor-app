"""
core/worker.py
Background thread worker — runs one job (compress OR extract_audio)
and posts typed messages into a queue.

Message types:
  {"type": "log",      "message": str}
  {"type": "progress", "pct": float, "elapsed": float, "eta": float}
  {"type": "done",     "result": dict}
  {"type": "error",    "message": str}

Job dict keys:
  Compress:       input_path, output_path, bitrate, mode="compress"
  Extract audio:  input_path, output_path, audio_fmt, audio_bitrate, mode="audio"
"""

import queue
import threading

from core.compressor import AudioExtractor, VideoCompressor


class CompressionWorker(threading.Thread):

    def __init__(self, job: dict, result_queue: queue.Queue):
        super().__init__(daemon=True)
        self._job = job
        self._queue = result_queue

    def run(self):
        def on_log(msg: str):
            self._queue.put({"type": "log", "message": msg})

        def on_progress(pct: float, elapsed: float, eta: float):
            self._queue.put({"type": "progress", "pct": pct,
                             "elapsed": elapsed, "eta": eta})

        mode = self._job.get("mode", "compress")

        try:
            if mode == "audio":
                result = AudioExtractor.extract(
                    input_path   = self._job.get("input_path", ""),
                    output_path  = self._job.get("output_path", ""),
                    fmt          = self._job.get("audio_fmt", "mp3"),
                    audio_bitrate= self._job.get("audio_bitrate", "192k"),
                    on_log       = on_log,
                    on_progress  = on_progress,
                )
            else:
                result = VideoCompressor.compress(
                    input_path  = self._job.get("input_path", ""),
                    output_path = self._job.get("output_path", ""),
                    bitrate     = self._job.get("bitrate", "1500k"),
                    on_log      = on_log,
                    on_progress = on_progress,
                )
            self._queue.put({"type": "done", "result": result})
        except Exception as exc:
            self._queue.put({"type": "error", "message": str(exc)})
