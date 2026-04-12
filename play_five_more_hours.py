#!/usr/bin/env python3
"""
Plays a clip of "Five More Hours" by Deorro (Justin Durelo) every 5 minutes.
Fully self-contained: auto-installs all dependencies on first run.

Usage:
    python play_five_more_hours.py

Press Ctrl+C to stop.
"""

import os
import sys
import subprocess
import time
import tempfile
import zipfile
import io
import shutil
import urllib.request

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
TOOLS_DIR = os.path.join(SCRIPT_DIR, ".tools")
AUDIO_DIR = os.path.join(SCRIPT_DIR, ".audio_cache")
AUDIO_FILE = os.path.join(AUDIO_DIR, "five_more_hours_clip.mp3")

SONG_SEARCH = "Deorro Five More Hours official audio"
CLIP_START = 52        # start of the iconic drop
CLIP_DURATION = 30     # seconds to play
INTERVAL = 5 * 60      # 5 minutes


def pip_install(package):
    """Install a Python package if not already installed."""
    print(f"  Installing {package} ...")
    subprocess.check_call(
        [sys.executable, "-m", "pip", "install", "--quiet", package],
        stdout=subprocess.DEVNULL,
    )


def ensure_python_deps():
    """Make sure yt-dlp and pygame are installed."""
    for pkg, import_name in [("yt-dlp", "yt_dlp"), ("pygame", "pygame")]:
        try:
            __import__(import_name)
        except ImportError:
            pip_install(pkg)


def get_ffmpeg_path():
    """Return path to ffmpeg, downloading a portable copy if needed."""
    # Check if ffmpeg is already on PATH
    if shutil.which("ffmpeg"):
        return shutil.which("ffmpeg")

    # Check our local tools folder
    local_ffmpeg = os.path.join(TOOLS_DIR, "ffmpeg.exe")
    if os.path.exists(local_ffmpeg):
        return local_ffmpeg

    # Download portable ffmpeg for Windows
    print("  Downloading portable ffmpeg (one-time, ~90 MB) ...")
    os.makedirs(TOOLS_DIR, exist_ok=True)
    url = "https://github.com/BtbN/FFmpeg-Builds/releases/download/latest/ffmpeg-master-latest-win64-gpl.zip"
    urllib.request.urlretrieve(url, os.path.join(TOOLS_DIR, "ffmpeg.zip"))

    print("  Extracting ffmpeg ...")
    with zipfile.ZipFile(os.path.join(TOOLS_DIR, "ffmpeg.zip"), "r") as zf:
        for member in zf.namelist():
            basename = os.path.basename(member)
            if basename in ("ffmpeg.exe", "ffprobe.exe"):
                with zf.open(member) as src, open(os.path.join(TOOLS_DIR, basename), "wb") as dst:
                    dst.write(src.read())

    os.remove(os.path.join(TOOLS_DIR, "ffmpeg.zip"))
    print("  ffmpeg ready!")
    return local_ffmpeg


def download_clip(ffmpeg_path):
    """Download the song and cut a clip."""
    os.makedirs(AUDIO_DIR, exist_ok=True)

    if os.path.exists(AUDIO_FILE):
        print(f"Clip already cached.")
        return True

    ffmpeg_dir = os.path.dirname(ffmpeg_path) if ffmpeg_path else None

    print("Downloading 'Five More Hours' by Deorro ...")
    with tempfile.TemporaryDirectory() as tmpdir:
        full_audio = os.path.join(tmpdir, "full.%(ext)s")
        dl_cmd = [
            sys.executable, "-m", "yt_dlp",
            f"ytsearch1:{SONG_SEARCH}",
            "-x",
            "--audio-format", "mp3",
            "-o", full_audio,
            "--no-playlist",
        ]
        if ffmpeg_dir:
            dl_cmd += ["--ffmpeg-location", ffmpeg_dir]

        result = subprocess.run(dl_cmd, capture_output=True, text=True)
        if result.returncode != 0:
            print(f"Download failed:\n{result.stderr}")
            return False

        # Find downloaded file
        downloaded = None
        for f in os.listdir(tmpdir):
            if f.endswith(".mp3"):
                downloaded = os.path.join(tmpdir, f)
                break

        if not downloaded:
            print("Could not find downloaded mp3.")
            return False

        # Cut the clip
        clip_cmd = [
            ffmpeg_path, "-y",
            "-i", downloaded,
            "-ss", str(CLIP_START),
            "-t", str(CLIP_DURATION),
            "-q:a", "2",
            AUDIO_FILE,
        ]
        result = subprocess.run(clip_cmd, capture_output=True, text=True)
        if result.returncode != 0:
            print(f"Clip extraction failed:\n{result.stderr}")
            return False

    print("Clip ready!")
    return True


def play_clip():
    """Play the audio clip."""
    import pygame
    pygame.mixer.init()
    pygame.mixer.music.load(AUDIO_FILE)
    pygame.mixer.music.play()
    while pygame.mixer.music.get_busy():
        time.sleep(0.5)
    pygame.mixer.quit()


def main():
    print("==========================================")
    print("  Five More Hours by Deorro - Auto Player")
    print("==========================================\n")

    # Step 1: Install dependencies
    print("[1/3] Checking dependencies ...")
    ensure_python_deps()

    # Step 2: Get ffmpeg
    print("[2/3] Checking ffmpeg ...")
    ffmpeg_path = get_ffmpeg_path()
    if not ffmpeg_path:
        print("ERROR: Could not find or download ffmpeg.")
        sys.exit(1)

    # Step 3: Download song
    print("[3/3] Preparing audio clip ...")
    if not download_clip(ffmpeg_path):
        print("ERROR: Failed to download the song.")
        sys.exit(1)

    print(f"\nAll set! Playing a {CLIP_DURATION}s clip every {INTERVAL // 60} minutes.")
    print("Press Ctrl+C to stop.\n")

    play_count = 0
    try:
        while True:
            play_count += 1
            now = time.strftime("%H:%M:%S")
            print(f"[{now}] Playing clip (#{play_count}) ...")
            play_clip()
            print(f"         Done. Next play in {INTERVAL // 60} minutes.\n")
            time.sleep(INTERVAL)
    except KeyboardInterrupt:
        print(f"\nStopped. Played {play_count} time(s).")


if __name__ == "__main__":
    main()
