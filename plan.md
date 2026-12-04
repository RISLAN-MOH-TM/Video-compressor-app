# Implementation Plan — Video Compressor Desktop App

## Problem Statement
Convert a terminal-based Python video compressor (`main.py`) into a polished desktop application with a modern GUI, quality presets, smart output naming, real-time progress feedback, batch processing, and a standalone `.exe` package.

## Requirements
- Modern GUI using CustomTkinter (dark theme, rounded buttons)
- Smart output auto-naming: `filename_compressed.mp4` in same folder, with Save As override
- Quality presets: High Quality (3000k), Balanced (1500k), Small File (800k) + custom bitrate entry
- Estimated output size preview before compressing
- Real-time progress log and progress bar during compression (background thread, UI never freezes)
- Result card after compression showing original size, compressed size, % reduction
- Batch processing: queue multiple files, compress in sequence
- "Open Output Folder" button after completion
- Package as standalone `.exe` via PyInstaller

## Background
- Existing code is in `main.py` (workspace root)
- Core logic: load video with `moviepy.VideoFileClip`, re-encode with `libx264` codec at chosen bitrate, `aac` audio
- Stack: Python, moviepy, customtkinter, PyInstaller

## Architecture

```
app.py
  └── MainWindow (ui/main_window.py)
        ├── FilePanel (ui/file_panel.py)
        ├── SettingsPanel (ui/settings_panel.py)
        ├── ProgressPanel (ui/progress_panel.py)
        └── CompressionController (core/controller.py)
              └── CompressionWorker (core/worker.py)
                    └── VideoCompressor (core/compressor.py)
```

## File Structure

```
video-compressor-app/
├── app.py                  # Entry point
├── core/
│   ├── __init__.py
│   ├── compressor.py       # Refactored VideoCompressor class
│   ├── worker.py           # Background thread worker
│   └── controller.py       # Bridges UI ↔ worker via queue + poll()
├── ui/
│   ├── __init__.py
│   ├── main_window.py      # Root window, layout, Compress button
│   ├── file_panel.py       # File picker, output path
│   ├── settings_panel.py   # Presets, bitrate entry, estimated size
│   └── progress_panel.py   # Log, progress bar, result card
├── assets/
│   └── icon.ico            # App icon (replace with your own)
├── requirements.txt
├── build.spec              # PyInstaller spec
├── build.bat               # One-click build script (Windows)
├── plan.md                 # This file
└── README.md
```

## Task Breakdown

### Task 1 — Project Scaffold & Core Compression Module ✅
Refactored `main.py` into `core/compressor.py` as a `VideoCompressor` class.
- `compress(input, output, bitrate, on_log)` → returns result dict
- `get_duration(path)` → float seconds (for size estimation)

### Task 2 — Background Worker with Thread & Queue ✅
- `CompressionWorker(threading.Thread)` posts typed messages into a `queue.Queue`
- `CompressionController` runs jobs sequentially, exposes `poll()` for safe UI dispatch

### Task 3 — Main Window Shell ✅
- `MainWindow(ctk.CTk)`: dark theme, two-column grid, header with theme toggle, footer

### Task 4 — File Panel ✅
- Multi-file selection, auto-named output paths, optional output folder override

### Task 5 — Settings Panel ✅
- Three preset buttons (highlighted on selection), custom numeric entry, estimated size label

### Task 6 — Progress Panel ✅
- Scrollable log, indeterminate progress bar, job counter, color-coded result card, Open Folder

### Task 7 — Compress Button & Full Wiring ✅
- Validation, disable/enable controls, controller callbacks, `.after()` poll loop

### Task 8 — PyInstaller Packaging ✅
- `build.spec` with hidden imports for moviepy, customtkinter, imageio
- `build.bat` one-click build script

## How to Run

```bash
# Install dependencies
pip install -r requirements.txt

# Run the app
python app.py
```

## How to Build the .exe

```bat
build.bat
```

The compiled executable will be at `dist\VideoCompressor.exe`.

## Notes
- Replace `assets/icon.ico` with any `.ico` file to customize the app icon.
- The `icon.ico` is optional — the app runs without it.
- PyInstaller bundles ffmpeg via `imageio_ffmpeg`, so no separate ffmpeg install is needed on target machines.
