#!/usr/bin/env python3
"""
Plays a clip of "Five More Hours" by Deorro (Justin Durelo) every 5 minutes.

Requirements (install if missing):
    pip install yt-dlp pygame

Usage:
    python3 play_five_more_hours.py        # run in foreground
    nohup python3 play_five_more_hours.py & # run in background

Press Ctrl+C to stop.
"""

import os
import sys
import time
import subprocess
import tempfile

SONG_SEARCH = "Deorro Five More Hours official audio"
CLIP_START = 52        # start timestamp in seconds (the iconic drop)
CLIP_DURATION = 30     # play 30 seconds of the song
INTERVAL = 5 * 60      # 5 minutes in seconds
AUDIO_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".audio_cache")
AUDIO_FILE = os.path.join(AUDIO_DIR, "five_more_hours_clip.mp3")


def download_clip():
    """Download the song and extract a clip using yt-dlp + ffmpeg."""
    os.makedirs(AUDIO_DIR, exist_ok=True)

    if os.path.exists(AUDIO_FILE):
        print(f"Clip already cached at {AUDIO_FILE}")
        return True

    print("Downloading 'Five More Hours' by Deorro ...")
    with tempfile.TemporaryDirectory() as tmpdir:
        full_audio = os.path.join(tmpdir, "full.%(ext)s")
        # Download best audio via yt-dlp search
        dl_cmd = [
            "yt-dlp",
            f"ytsearch1:{SONG_SEARCH}",
            "-x",
            "--audio-format", "mp3",
            "-o", full_audio,
            "--no-playlist",
        ]
        result = subprocess.run(dl_cmd, capture_output=True, text=True)
        if result.returncode != 0:
            print(f"Download failed:\n{result.stderr}")
            return False

        # Find the downloaded file
        downloaded = None
        for f in os.listdir(tmpdir):
            if f.endswith(".mp3"):
                downloaded = os.path.join(tmpdir, f)
                break

        if not downloaded:
            print("Could not find downloaded mp3.")
            return False

        # Extract clip with ffmpeg
        clip_cmd = [
            "ffmpeg", "-y",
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

    print(f"Clip saved to {AUDIO_FILE}")
    return True


def play_clip():
    """Play the audio clip using pygame (cross-platform)."""
    try:
        import pygame
        pygame.mixer.init()
        pygame.mixer.music.load(AUDIO_FILE)
        pygame.mixer.music.play()
        while pygame.mixer.music.get_busy():
            time.sleep(0.5)
        pygame.mixer.quit()
    except Exception:
        # Fallback: try ffplay (comes with ffmpeg)
        subprocess.run(
            ["ffplay", "-nodisp", "-autoexit", "-loglevel", "quiet", AUDIO_FILE],
            check=False,
        )


def main():
    print("=== Five More Hours - Repeat Player ===")
    print(f"Plays a {CLIP_DURATION}s clip every {INTERVAL // 60} minutes.")
    print("Press Ctrl+C to stop.\n")

    if not download_clip():
        print("Failed to get the audio. Make sure yt-dlp and ffmpeg are installed.")
        sys.exit(1)

    play_count = 0
    try:
        while True:
            play_count += 1
            now = time.strftime("%H:%M:%S")
            print(f"[{now}] Playing clip (#{play_count}) ...")
            play_clip()
            print(f"[{now}] Done. Next play in {INTERVAL // 60} minutes.\n")
            time.sleep(INTERVAL)
    except KeyboardInterrupt:
        print("\nStopped. Played {play_count} time(s).")


if __name__ == "__main__":
    main()
