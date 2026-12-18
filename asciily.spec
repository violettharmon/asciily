# -*- mode: python ; coding: utf-8 -*-

from PyInstaller.utils.hooks import collect_all, collect_data_files

pygame_datas, pygame_binaries, pygame_hiddenimports = collect_all("pygame")
cv2_datas = collect_data_files("cv2")

a = Analysis(
    ["ui_launcher.py"],
    pathex=["."],
    binaries=pygame_binaries,
    datas=[
        ("assets/asciily.ico", "assets"), ("assets/logo.png", "assets"), ("assets/ffmpeg.exe", "."), *pygame_datas, *cv2_datas],
    hiddenimports=[
        "asciily_core",
        "exporter",
        "numpy",
        "cv2",
        *pygame_hiddenimports,
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name="asciily",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon="assets/asciily.ico",
)