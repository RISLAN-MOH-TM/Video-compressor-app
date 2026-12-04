"""
core/worker.py
Background thread worker — runs one compression job and posts typed
messages into a queue.

Message types:
  {"type": "log",      "message": str}
  {"type": "progress", "pct": float, "elapsed": float, "eta": float}
  {"type": "done",     "result": dict}
  {"type": "error",    "message": str}
"""

import queue
import threading

from core.compressor import VideoCompressor


class CompressionWorker(threading.Thread):

    def __init__(self, job: dict, result_queue: queue.Queue):
        super().__init__(daemon=True)
        self._job = job
        self._queue = result_queue

    def run(self):
        input_path  = self._job.get("input_path", "")
        output_path = self._job.get("output_path", "")
        bitrate     = self._job.get("bitrate", "1500k")

        def on_log(msg: str):
            self._queue.put({"type": "log", "message": msg})

        def on_progress(pct: float, elapsed: float, eta: float):
            self._queue.put({
                "type": "progress",
                "pct": pct,
                "elapsed": elapsed,
                "eta": eta,
            })

        try:
            result = VideoCompressor.compress(
                input_path=input_path,
                output_path=output_path,
                bitrate=bitrate,
                on_log=on_log,
                on_progress=on_progress,
            )
            self._queue.put({"type": "done", "result": result})
        except Exception as exc:
            self._queue.put({"type": "error", "message": str(exc)})
