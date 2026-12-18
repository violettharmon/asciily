<p align="center">
  <img src="assets/logo.png" alt="asciily logo" width="120">
</p>

<h1 align="center">asciily</h1>

![License: GPL v3](https://img.shields.io/badge/License-GPLv3-blue.svg)
![Platform: Windows](https://img.shields.io/badge/Platform-Windows-0078D6?logo=windows&logoColor=white)
![Python: 3.13+](https://img.shields.io/badge/Python-3.13+-3776AB?logo=python&logoColor=white)

**asciily** — desktop ASCII video player and batch exporter with a custom Tkinter launcher, Dark/Light themes, RU/EN localization, native DWM dark titlebar integration on Windows, and audio-preserving video export.

---

## Features

- **ASCII Video Player** — real-time playback of video as ASCII art.
- **Batch Exporter** — convert videos in bulk with preserved audio tracks via `ffmpeg`.
- **Custom Launcher UI** — built with Tkinter featuring:
  - **Dark / Light** theme switching
  - **RU / EN** interface localization
  - **Native Windows polish** — DWM dark titlebar support and smooth window close/resize handling.
- **Self-contained Windows Build** — official release archives come bundled with `ffmpeg.exe` (no manual `PATH` setup required).

---

## Quick Start (Windows Release)

1. Download the latest `asciily-windows.zip` from [**Releases**](https://github.com/violettharmon/asciily/releases).
2. Extract the archive to any folder.
3. Run `asciily.exe`.

> **Note:** `ffmpeg.exe` is already bundled inside the Windows executable — you do **not** need to install FFmpeg separately.

---

## Run from Source

### Requirements
- **Python 3.13+**
- **FFmpeg** installed and available in your system `PATH` (required for audio-preserving video export when running from source).

### Installation & Launch
```bash
git clone [https://github.com/violettharmon/asciily.git](https://github.com/violettharmon/asciily.git)
cd asciily
pip install -r requirements.txt
python ui_launcher.py