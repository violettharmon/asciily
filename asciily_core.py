import argparse
import ctypes
import os
import shutil
import subprocess
import tempfile
import time
from dataclasses import dataclass

import cv2
import numpy as np

DEFAULT_CHARS = " .`^\",:;Il!i~+_-?][}{1)(|/tfjrxnuvczXYUJCLQ0OZmwqpdbkhao*#MW&8%B@$"
WINDOW_TITLE = "asciily |   space: pause    r: restart    q or esc: quit"


@dataclass
class RenderConfig:
    input_path: str
    cols: int = 200
    chars: str = DEFAULT_CHARS
    threshold: float = 10.0
    glow: float = 0.95
    aspect_scale: float = 0.52
    cell_w: int = 6
    cell_h: int = 10
    blur_sigma: float = 1.6
    loop: bool = True
    no_audio: bool = False


def force_dark_window(win_name: str, retries: int = 20) -> bool:
    if os.name != "nt":
        return False

    user32 = ctypes.windll.user32
    dwmapi = ctypes.windll.dwmapi

    dwmapi.DwmSetWindowAttribute.argtypes = [
        ctypes.c_void_p,
        ctypes.c_uint,
        ctypes.c_void_p,
        ctypes.c_uint,
    ]
    dwmapi.DwmSetWindowAttribute.restype = ctypes.c_long

    hwnd = 0
    for _ in range(retries):
        hwnd = user32.FindWindowW(None, win_name)
        if hwnd:
            break
        time.sleep(0.02)
    if not hwnd:
        return False

    dark = ctypes.c_int(1)
    hr = dwmapi.DwmSetWindowAttribute(hwnd, 20, ctypes.byref(dark), ctypes.sizeof(dark))
    if hr != 0:
        hr = dwmapi.DwmSetWindowAttribute(hwnd, 19, ctypes.byref(dark), ctypes.sizeof(dark))

    swp_flags = 0x0002 | 0x0001 | 0x0004 | 0x0020
    user32.SetWindowPos(hwnd, 0, 0, 0, 0, 0, swp_flags)
    return hr == 0


def _is_window_closed(win_name: str) -> bool:
    if os.name == "nt":
        user32 = ctypes.windll.user32
        hwnd = user32.FindWindowW(None, win_name)
        if not hwnd:
            return True
        if not bool(user32.IsWindow(hwnd)) or not bool(user32.IsWindowVisible(hwnd)):
            return True
    try:
        return cv2.getWindowProperty(win_name, cv2.WND_PROP_VISIBLE) < 1
    except cv2.error:
        return True


def clean_path(raw: str) -> str:
    return raw.strip().strip('"').strip("'")


def ask_input_path() -> str:
    while True:
        path = clean_path(input("Path to video: "))
        if not path:
            continue
        if os.path.isfile(path):
            return path
        print(f"File not found: {path}")


import sys


def resolve_ffmpeg() -> str | None:
    env_path = os.environ.get("ASCIILY_FFMPEG")
    if env_path and os.path.isfile(env_path):
        return env_path

    found = shutil.which("ffmpeg")
    if found:
        return found

    search_dirs: list[str] = []
    if getattr(sys, "frozen", False):
        search_dirs.append(os.path.dirname(os.path.abspath(sys.executable)))
        meipass = getattr(sys, "_MEIPASS", None)
        if meipass:
            search_dirs.append(meipass)
    search_dirs.append(os.path.dirname(os.path.abspath(__file__)))

    for folder in search_dirs:
        for rel in ("ffmpeg.exe", os.path.join("assets", "ffmpeg.exe")):
            candidate = os.path.join(folder, rel)
            if os.path.isfile(candidate):
                return candidate

    return None


def extract_audio_wav(video_path: str, out_wav: str) -> bool:
    ffmpeg = resolve_ffmpeg()
    if not ffmpeg:
        return False
    cmd = [
        ffmpeg,
        "-y",
        "-i",
        video_path,
        "-vn",
        "-ac",
        "2",
        "-ar",
        "44100",
        "-f",
        "wav",
        out_wav,
    ]
    creationflags = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
    res = subprocess.run(
        cmd,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        creationflags=creationflags,
    )
    return res.returncode == 0 and os.path.isfile(out_wav) and os.path.getsize(out_wav) > 1024


def build_sprite_atlas(chars: str, cell_w: int, cell_h: int) -> np.ndarray:
    font = cv2.FONT_HERSHEY_SIMPLEX
    scale = max(0.22, cell_h / 24.0)
    thickness = max(1, int(round(cell_h / 10.0)))

    atlas = np.zeros((len(chars), cell_h, cell_w), dtype=np.float32)
    for i, ch in enumerate(chars):
        if ch == " ":
            continue
        tile = np.zeros((cell_h, cell_w), dtype=np.uint8)
        (tw, th), baseline = cv2.getTextSize(ch, font, scale, thickness)
        x = max(0, (cell_w - tw) // 2)
        y = min(cell_h - 1, max(th, (cell_h + th) // 2 - baseline // 2))
        cv2.putText(tile, ch, (x, y), font, scale, 255, thickness, cv2.LINE_AA)
        atlas[i] = tile.astype(np.float32) / 255.0
    return atlas


def frame_to_ascii(
    frame_bgr: np.ndarray,
    config: RenderConfig,
    atlas: np.ndarray,
) -> np.ndarray:
    h, w, _ = frame_bgr.shape
    aspect = h / max(w, 1)
    rows = max(1, int(config.cols * aspect * config.aspect_scale))
    chars_len = max(1, atlas.shape[0])

    small_bgr = cv2.resize(frame_bgr, (config.cols, rows), interpolation=cv2.INTER_AREA).astype(np.float32)
    luma = 0.114 * small_bgr[:, :, 0] + 0.587 * small_bgr[:, :, 1] + 0.299 * small_bgr[:, :, 2]

    mask_soft = np.clip((luma - config.threshold) / 32.0, 0.0, 1.0)
    active = luma > (config.threshold * 0.55)

    idx = np.clip((luma / 256.0) * chars_len, 0, chars_len - 1).astype(np.int32)
    masks = atlas[idx]

    halo_grid = cv2.GaussianBlur(luma.astype(np.float32), (0, 0), config.blur_sigma)
    halo_norm = np.clip((halo_grid - config.threshold) / 140.0, 0.0, 1.0) * config.glow

    highlight = np.clip((luma - 145.0) / 110.0, 0.0, 1.0) * config.glow
    fg = np.clip(small_bgr * 1.4 + highlight[:, :, None] * 155.0, 0.0, 255.0)

    ink = np.clip(masks * 1.2 + halo_norm[:, :, None, None] * 0.22, 0.0, 1.0)[:, :, :, :, None]
    cell = fg[:, :, None, None, :] * ink
    cell = cell * mask_soft[:, :, None, None, None]
    cell = np.where(active[:, :, None, None, None], cell, 0.0)

    return cell.transpose(0, 2, 1, 3, 4).reshape(rows * config.cell_h, config.cols * config.cell_w, 3).astype(np.uint8)


def play_video(config: RenderConfig) -> None:
    cap = cv2.VideoCapture(config.input_path)
    if not cap.isOpened():
        raise RuntimeError(f"Failed to open video: {config.input_path}")

    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    charset = config.chars if len(config.chars) > 0 else DEFAULT_CHARS
    atlas = build_sprite_atlas(charset, cell_w=config.cell_w, cell_h=config.cell_h)

    audio_enabled = False
    pygame_mixer = None
    tmpdir_obj = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
    wav_path = os.path.join(tmpdir_obj.name, "audio.wav")

    if not config.no_audio:
        try:
            import pygame

            pygame.mixer.init()
            if extract_audio_wav(config.input_path, wav_path):
                pygame.mixer.music.load(wav_path)
                pygame.mixer.music.play(-1 if config.loop else 0)
                pygame_mixer = pygame.mixer
                audio_enabled = True
        except Exception:
            audio_enabled = False

    cv2.namedWindow(WINDOW_TITLE, cv2.WINDOW_NORMAL)

    paused = False
    last_frame = None
    dark_done = False
    shown_once = False
    fallback_start = time.perf_counter()
    pause_started = 0.0
    paused_total = 0.0
    current_frame_idx = -1
    last_frame_shape: tuple[int, int] | None = None

    try:
        while True:
            if not paused:
                if audio_enabled and pygame_mixer is not None:
                    pos_ms = pygame_mixer.music.get_pos()
                    if pos_ms < 0:
                        if not config.loop:
                            break
                        elapsed_s = time.perf_counter() - fallback_start - paused_total
                    else:
                        elapsed_s = pos_ms / 1000.0
                else:
                    elapsed_s = time.perf_counter() - fallback_start - paused_total

                target_idx = int(elapsed_s * fps)
                if target_idx > current_frame_idx:
                    skip = target_idx - current_frame_idx - 1
                    for _ in range(skip):
                        cap.grab()
                        current_frame_idx += 1

                    ok, frame = cap.read()
                    current_frame_idx += 1
                    if not ok:
                        if config.loop:
                            cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
                            current_frame_idx = -1
                            fallback_start = time.perf_counter()
                            paused_total = 0.0
                            if audio_enabled and pygame_mixer is not None:
                                pygame_mixer.music.play(-1)
                            continue
                        break

                    last_frame = frame_to_ascii(frame, config, atlas)

            if last_frame is not None:
                fh, fw = last_frame.shape[:2]
                if last_frame_shape != (fh, fw):
                    last_frame_shape = (fh, fw)
                    cv2.resizeWindow(WINDOW_TITLE, min(fw, 1280), min(fh, 720))
                try:
                    cv2.imshow(WINDOW_TITLE, last_frame)
                    shown_once = True
                except cv2.error:
                    break
                if not dark_done:
                    cv2.waitKey(1)
                    dark_done = force_dark_window(WINDOW_TITLE)

            if shown_once and _is_window_closed(WINDOW_TITLE):
                break

            key = cv2.waitKey(1) & 0xFF
            if key in (ord("q"), ord("Q"), 27):
                break
            if key == ord(" "):
                paused = not paused
                if paused:
                    pause_started = time.perf_counter()
                    if audio_enabled and pygame_mixer is not None:
                        pygame_mixer.music.pause()
                else:
                    paused_total += time.perf_counter() - pause_started
                    if audio_enabled and pygame_mixer is not None:
                        pygame_mixer.music.unpause()
            if key in (ord("r"), ord("R")):
                cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
                current_frame_idx = -1
                fallback_start = time.perf_counter()
                paused_total = 0.0
                paused = False
                if audio_enabled and pygame_mixer is not None:
                    pygame_mixer.music.play(-1 if config.loop else 0)
    finally:
        if audio_enabled and pygame_mixer is not None:
            try:
                pygame_mixer.music.stop()
                pygame_mixer.quit()
            except Exception:
                pass
        cap.release()
        try:
            cv2.destroyWindow(WINDOW_TITLE)
        except cv2.error:
            pass
        cv2.destroyAllWindows()
        try:
            cv2.waitKey(1)
        except cv2.error:
            pass
        tmpdir_obj.cleanup()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("input", nargs="?")
    parser.add_argument("--cols", type=int, default=200)
    parser.add_argument("--chars", default=DEFAULT_CHARS)
    parser.add_argument("--threshold", type=float, default=10.0)
    parser.add_argument("--glow", type=float, default=0.95)
    parser.add_argument("--aspect", type=float, default=0.52)
    parser.add_argument("--cell-w", type=int, default=6)
    parser.add_argument("--cell-h", type=int, default=10)
    parser.add_argument("--blur", type=float, default=1.6)
    parser.add_argument("--no-loop", action="store_true")
    parser.add_argument("--no-audio", action="store_true")
    args = parser.parse_args()

    input_path = clean_path(args.input) if args.input else ask_input_path()
    config = RenderConfig(
        input_path=input_path,
        cols=args.cols,
        chars=args.chars,
        threshold=args.threshold,
        glow=args.glow,
        aspect_scale=args.aspect,
        cell_w=args.cell_w,
        cell_h=args.cell_h,
        blur_sigma=args.blur,
        loop=not args.no_loop,
        no_audio=args.no_audio,
    )
    play_video(config)


if __name__ == "__main__":
    main()