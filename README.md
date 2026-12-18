# asciily

ASCII video player and batch exporter with a Tkinter launcher, custom theme switching (Dark / Light, RU / EN), DWM dark titlebar support on Windows, and native window close/resize handling.

## Requirements

- Python 3.13+
- `ffmpeg` installed and available in `PATH` (for audio-preserving video export)

## Run from source

```bash
pip install -r requirements.txt
python ui_launcher.py


## License

This project is licensed under the **GNU General Public License v3.0** — see [LICENSE](LICENSE) for details.

This software is provided "AS IS", without warranty of any kind. Bundled Windows builds include `ffmpeg.exe` under its applicable GPL/third-party terms; see `THIRD_PARTY_NOTICES.txt` and the release notes for the build source.