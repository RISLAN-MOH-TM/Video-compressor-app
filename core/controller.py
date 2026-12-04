"""
core/controller.py
CompressionController orchestrates one or more compression jobs.

The UI calls:
  - controller.start_batch(jobs, bitrate, on_log, on_job_done, on_batch_complete)
  - controller.poll()   <-- wired into a Tkinter .after() loop

All callbacks are dispatched from poll(), which always runs on the
main (UI) thread, so there is no Tkinter thread-safety issue.
"""

import queue
import threading
from typing import Callable, List, Optional

from core.worker import CompressionWorker


class CompressionController:
    """
    Runs a list of compression jobs sequentially in background threads
    and routes worker events back to the UI via a safe polling mechanism.
    """

    def __init__(self):
        self._queue: queue.Queue = queue.Queue()
        self._jobs: List[dict] = []
        self._current_index: int = 0
        self._bitrate: str = "1500k"
        self._running: bool = False
        self._cancelled: bool = False

        # Callbacks set by the UI
        self._on_log: Optional[Callable[[str], None]] = None
        self._on_progress: Optional[Callable[[float, float, float], None]] = None
        self._on_job_done: Optional[Callable[[int, int, dict], None]] = None
        self._on_job_error: Optional[Callable[[int, int, str], None]] = None
        self._on_batch_complete: Optional[Callable[[], None]] = None

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def start_batch(
        self,
        jobs: List[dict],
        bitrate: str,
        on_log: Callable[[str], None],
        on_job_done: Callable[[int, int, dict], None],
        on_job_error: Callable[[int, int, str], None],
        on_batch_complete: Callable[[], None],
        on_progress: Optional[Callable[[float, float, float], None]] = None,
    ):
        """
        Start compressing a list of jobs sequentially.

        Args:
            jobs:               List of {input_path, output_path} dicts.
            bitrate:            Bitrate string, e.g. "1500k".
            on_log:             Called with each log line (str).
            on_job_done:        Called with (job_index, total, result_dict) on success.
            on_job_error:       Called with (job_index, total, error_msg) on failure.
            on_batch_complete:  Called once all jobs finish (success or error).
        """
        if self._running:
            return

        self._jobs = jobs
        self._bitrate = bitrate
        self._current_index = 0
        self._running = True
        self._cancelled = False
        self._on_log = on_log
        self._on_progress = on_progress
        self._on_job_done = on_job_done
        self._on_job_error = on_job_error
        self._on_batch_complete = on_batch_complete

        # Drain any stale queue items
        while not self._queue.empty():
            try:
                self._queue.get_nowait()
            except queue.Empty:
                break

        self._launch_next_job()

    def cancel(self):
        """Request cancellation after the current job finishes."""
        self._cancelled = True

    def is_running(self) -> bool:
        return self._running

    def poll(self):
        """
        Drain pending messages from the worker queue and fire UI callbacks.
        Must be called regularly on the main thread (via .after()).
        """
        try:
            while True:
                msg = self._queue.get_nowait()
                self._handle_message(msg)
        except queue.Empty:
            pass

    # ------------------------------------------------------------------
    # Internal
    # ------------------------------------------------------------------

    def _launch_next_job(self):
        if self._current_index >= len(self._jobs) or self._cancelled:
            self._running = False
            if self._on_batch_complete:
                self._on_batch_complete()
            return

        job = dict(self._jobs[self._current_index])
        # Only set bitrate for compress jobs; audio jobs carry their own keys
        if job.get("mode", "compress") == "compress":
            job["bitrate"] = self._bitrate

        total = len(self._jobs)
        idx = self._current_index + 1

        if self._on_log:
            self._on_log(
                f"\n{'─' * 40}\n"
                f"🗂️  Job {idx} of {total}: {job['input_path']}\n"
                f"{'─' * 40}"
            )

        worker = CompressionWorker(job, self._queue)
        worker.start()

    def _handle_message(self, msg: dict):
        msg_type = msg.get("type")

        if msg_type == "log":
            if self._on_log:
                self._on_log(msg["message"])

        elif msg_type == "progress":
            if self._on_progress:
                self._on_progress(msg["pct"], msg["elapsed"], msg["eta"])

        elif msg_type == "done":
            total = len(self._jobs)
            idx = self._current_index
            if self._on_job_done:
                self._on_job_done(idx, total, msg["result"])
            self._current_index += 1
            self._launch_next_job()

        elif msg_type == "error":
            total = len(self._jobs)
            idx = self._current_index
            error_msg = msg["message"]
            if self._on_log:
                self._on_log(f"❌ Error on job {idx + 1}: {error_msg}")
            if self._on_job_error:
                self._on_job_error(idx, total, error_msg)
            self._current_index += 1
            self._launch_next_job()


# ---------------------------------------------------------------------------
# Quick CLI test
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    import sys
    import time

    if len(sys.argv) < 3:
        print("Usage: python controller.py <input.mp4> <output.mp4> [bitrate]")
        sys.exit(1)

    inp = sys.argv[1]
    out = sys.argv[2]
    br = sys.argv[3] if len(sys.argv) > 3 else "1500k"

    ctrl = CompressionController()
    done_event = threading.Event()

    def log(msg):
        print(f"[log] {msg}")

    def job_done(idx, total, result):
        print(f"[done] job {idx+1}/{total}: {result}")

    def job_error(idx, total, err):
        print(f"[error] job {idx+1}/{total}: {err}")

    def batch_complete():
        print("[batch_complete]")
        done_event.set()

    ctrl.start_batch(
        jobs=[{"input_path": inp, "output_path": out}],
        bitrate=br,
        on_log=log,
        on_job_done=job_done,
        on_job_error=job_error,
        on_batch_complete=batch_complete,
    )

    # Simulate the .after() poll loop
    while not done_event.is_set():
        ctrl.poll()
        time.sleep(0.1)

    print("All done.")
