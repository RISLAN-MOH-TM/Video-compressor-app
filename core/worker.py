"""
core/worker.py
Background thread worker that runs a single compression job and
posts typed messages into a queue for the controller to consume.
"""

import queue
import threading

from core.compressor import VideoCompressor


class CompressionWorker(threading.Thread):
    """
    Runs one compression job on a background thread.

    Posts dicts into `result_queue`:
        {"type": "log",   "message": str}
        {"type": "done",  "result": dict}
        {"type": "error", "message": str}
    """

    def __init__(self, job: dict, result_queue: queue.Queue):
        """
        Args:
            job: dict with keys: input_path, output_path, bitrate
            result_queue: shared queue the controller reads from
        """
        super().__init__(daemon=True)
        self._job = job
        self._queue = result_queue

    # ------------------------------------------------------------------
    def run(self):
        input_path = self._job.get("input_path", "")
        output_path = self._job.get("output_path", "")
        bitrate = self._job.get("bitrate", "1500k")

        def on_log(msg: str):
            self._queue.put({"type": "log", "message": msg})

        try:
            result = VideoCompressor.compress(
                input_path=input_path,
                output_path=output_path,
                bitrate=bitrate,
                on_log=on_log,
            )
            self._queue.put({"type": "done", "result": result})
        except Exception as exc:
            self._queue.put({"type": "error", "message": str(exc)})
