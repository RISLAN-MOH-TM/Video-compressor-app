# build.spec — PyInstaller spec for Video Compressor
# Run:  pyinstaller build.spec --clean

import sys
from PyInstaller.utils.hooks import collect_data_files, collect_submodules

block_cipher = None

# Collect all data files required by customtkinter (themes, fonts, images)
ctk_datas = collect_data_files("customtkinter")

# Collect moviepy data files (ffmpeg binary path config, etc.)
moviepy_datas = collect_data_files("moviepy")

a = Analysis(
    ["app.py"],
    pathex=[],
    binaries=[],
    datas=ctk_datas + moviepy_datas,
    hiddenimports=[
        # customtkinter
        "customtkinter",
        # moviepy
        "moviepy",
        "moviepy.video",
        "moviepy.audio",
        "moviepy.video.io",
        "moviepy.video.io.VideoFileClip",
        "moviepy.video.VideoClip",
        # imageio / ffmpeg backend
        "imageio",
        "imageio_ffmpeg",
        "imageio.plugins",
        "imageio.plugins.ffmpeg",
        # PIL (Pillow) used by moviepy
        "PIL",
        "PIL.Image",
        "PIL.ImageTk",
        # proglog used by moviepy
        "proglog",
        # numpy
        "numpy",
        "numpy.core",
        "numpy.lib",
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
    name="VideoCompressor",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,          # No terminal window
    disable_windowed_traceback=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon="assets/icon.ico" if sys.platform == "win32" else None,
)
