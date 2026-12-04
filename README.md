# Video Compressor

A desktop application for compressing video files using `libx264` and `aac` audio encoding, built with Python and CustomTkinter.

## Features

- 🎬 **Modern dark/light UI** — CustomTkinter with theme toggle
- 📁 **Multi-file selection** — batch compress multiple videos in sequence
- ⚙️ **Quality presets** — High (3000k), Balanced (1500k), Small (800k), or custom bitrate
- 📊 **Estimated output size** — before you compress
- ⏳ **Background compression** — UI stays responsive, real-time log output
- ✅ **Result card** — original vs compressed size, % reduction (color-coded)
- 📂 **Open Output Folder** — one click to find your compressed file
- 📦 **Standalone .exe** — no Python required on target machine

## Requirements

- Python 3.9+
- moviepy >= 2.0.0
- customtkinter >= 5.2.0

## Installation

```bash
pip install -r requirements.txt
```

## Usage

```bash
python app.py
```

1. Click **Select Video(s)** to add one or more video files.
2. Optionally click **Change Output Folder** to redirect compressed files.
3. Choose a quality preset or enter a custom bitrate.
4. Click **🚀 Compress**.
5. Watch the log, then see the result card when done.
6. Click **📂 Open Output Folder** to find your files.

## Output Naming

By default, compressed files are saved next to the original with `_compressed` appended:

```
my_video.mp4  →  my_video_compressed.mp4
```

## Building a Standalone .exe (Windows)

```bat
build.bat
```

Output: `dist\VideoCompressor.exe` — no Python installation required.

## Supported Input Formats

`.mp4`, `.mov`, `.avi`, `.mkv`, `.webm`, `.m4v`, `.flv`, `.wmv` (any format supported by ffmpeg)

## Bitrate Guide

| Preset | Bitrate | Best for |
|--------|---------|----------|
| High Quality | 3000k | Archival, editing masters |
| Balanced | 1500k | General sharing, good quality |
| Small File | 800k | Web upload, messaging |
| Custom | 100–10000k | Fine-grained control |
