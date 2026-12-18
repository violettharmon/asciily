import os
import subprocess
import tempfile
from typing import Callable

import cv2

from asciily_core import DEFAULT_CHARS, RenderConfig, build_sprite_atlas, frame_to_ascii, resolve_ffmpeg


def export_video(
    config: RenderConfig,
    output_path: str,
    keep_audio: bool = True,
    progress_callback: Callable[[int, int], None] | None = None,
    cancel_check: Callable[[], bool] | None = None,
) -> str:
    ffmpeg = resolve_ffmpeg()
    if not ffmpeg:
        raise RuntimeError("ffmpeg not found")

    cap = cv2.VideoCapture(config.input_path)
    if not cap.isOpened():
        raise RuntimeError(f"Failed to open video: {config.input_path}")

    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
    charset = config.chars if len(config.chars) > 0 else DEFAULT_CHARS
    atlas = build_sprite_atlas(charset, cell_w=config.cell_w, cell_h=config.cell_h)

    os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
    tmpdir_obj = tempfile.TemporaryDirectory()
    temp_video = os.path.join(tmpdir_obj.name, "rendered.mp4")

    writer = None
    processed = 0

    try:
        while True:
            if cancel_check and cancel_check():
                raise RuntimeError("Export cancelled")

            ok, frame = cap.read()
            if not ok:
                break

            rendered = frame_to_ascii(frame, config, atlas)
            if writer is None:
                h, w, _ = rendered.shape
                fourcc = cv2.VideoWriter_fourcc(*"mp4v")
                writer = cv2.VideoWriter(temp_video, fourcc, fps, (w, h))
                if not writer.isOpened():
                    raise RuntimeError("Failed to initialize video writer")

            writer.write(rendered)
            processed += 1
            if progress_callback:
                progress_callback(processed, total_frames)

        if writer is not None:
            writer.release()
            writer = None
        cap.release()
        cap = None

        if not os.path.isfile(temp_video):
            raise RuntimeError("No frames rendered")

        ext = os.path.splitext(output_path)[1].lower()
        if ext == ".webm":
            cmd = [ffmpeg, "-y", "-i", temp_video]
            if keep_audio:
                cmd += ["-i", config.input_path, "-map", "0:v:0", "-map", "1:a?", "-c:v", "libvpx-vp9", "-b:v", "2M", "-c:a", "libopus", "-shortest"]
            else:
                cmd += ["-c:v", "libvpx-vp9", "-b:v", "2M", "-an"]
            cmd.append(output_path)
        else:
            cmd = [ffmpeg, "-y", "-i", temp_video]
            if keep_audio:
                cmd += ["-i", config.input_path, "-map", "0:v:0", "-map", "1:a?", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", "-c:a", "aac", "-shortest"]
            else:
                cmd += ["-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", "-an"]
            cmd.append(output_path)

        res = subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        if res.returncode != 0 or not os.path.isfile(output_path):
            raise RuntimeError("ffmpeg muxing failed")

        return output_path
    finally:
        if writer is not None:
            writer.release()
        if cap is not None:
            cap.release()
        tmpdir_obj.cleanup()