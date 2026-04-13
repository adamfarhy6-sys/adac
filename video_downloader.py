#!/usr/bin/env python3
"""
Video Downloader - Download videos from URLs using yt-dlp.

Supports 1000+ sites including YouTube, Twitter/X, TikTok, Instagram,
Reddit, Vimeo, Dailymotion, Facebook, and many more.

Usage:
    python3 video_downloader.py <URL> [OPTIONS]

Examples:
    python3 video_downloader.py "https://www.youtube.com/watch?v=dQw4w9WgXcQ"
    python3 video_downloader.py "https://twitter.com/user/status/123" -o ~/Videos
    python3 video_downloader.py "https://www.tiktok.com/@user/video/123" --audio-only
    python3 video_downloader.py "https://www.reddit.com/r/sub/comments/abc/title/" --quality 720
"""

import argparse
import os
import sys
import json
import time

try:
    import yt_dlp
except ImportError:
    print("ERROR: yt-dlp is not installed. Install it with: pip3 install yt-dlp")
    sys.exit(1)


class DownloadProgress:
    """Tracks and displays download progress."""

    def __init__(self):
        self.start_time = None

    def hook(self, d):
        if d["status"] == "downloading":
            if self.start_time is None:
                self.start_time = time.time()

            total = d.get("total_bytes") or d.get("total_bytes_estimate") or 0
            downloaded = d.get("downloaded_bytes", 0)
            speed = d.get("speed")
            eta = d.get("eta")

            if total > 0:
                pct = downloaded / total * 100
                bar_len = 30
                filled = int(bar_len * downloaded / total)
                bar = "#" * filled + "-" * (bar_len - filled)

                parts = [f"\r  [{bar}] {pct:5.1f}%"]
                parts.append(f"  {self._fmt_size(downloaded)}/{self._fmt_size(total)}")

                if speed:
                    parts.append(f"  {self._fmt_size(speed)}/s")
                if eta:
                    parts.append(f"  ETA {eta}s")

                print("".join(parts), end="", flush=True)
            else:
                print(f"\r  Downloaded: {self._fmt_size(downloaded)}", end="", flush=True)

        elif d["status"] == "finished":
            elapsed = time.time() - self.start_time if self.start_time else 0
            size = d.get("total_bytes") or d.get("downloaded_bytes", 0)
            print(f"\n  Done! {self._fmt_size(size)} in {elapsed:.1f}s")
            self.start_time = None

    @staticmethod
    def _fmt_size(b):
        for unit in ["B", "KB", "MB", "GB"]:
            if b < 1024:
                return f"{b:.1f}{unit}"
            b /= 1024
        return f"{b:.1f}TB"


def get_info(url):
    """Fetch video info without downloading."""
    opts = {
        "quiet": True,
        "no_warnings": True,
        "extract_flat": False,
    }
    with yt_dlp.YoutubeDL(opts) as ydl:
        return ydl.extract_info(url, download=False)


def download(url, output_dir=".", quality=None, audio_only=False, format_str=None):
    """
    Download video from URL.

    Args:
        url: Video URL
        output_dir: Directory to save to (default: current dir)
        quality: Max video height (e.g. 720, 1080). None = best available.
        audio_only: If True, extract audio only as mp3.
        format_str: Raw yt-dlp format string (overrides quality/audio_only).

    Returns:
        Path to downloaded file, or None on failure.
    """
    output_dir = os.path.abspath(output_dir)
    os.makedirs(output_dir, exist_ok=True)

    progress = DownloadProgress()

    opts = {
        "outtmpl": os.path.join(output_dir, "%(title).120s [%(id)s].%(ext)s"),
        "progress_hooks": [progress.hook],
        "noplaylist": True,
        "no_warnings": False,
        "ignoreerrors": False,
        "retries": 3,
        "fragment_retries": 3,
        "merge_output_format": "mp4",
        # Embed metadata
        "writethumbnail": False,
        "postprocessors": [],
    }

    # Format selection
    if format_str:
        opts["format"] = format_str
    elif audio_only:
        opts["format"] = "bestaudio/best"
        opts["postprocessors"].append({
            "key": "FFmpegExtractAudio",
            "preferredcodec": "mp3",
            "preferredquality": "192",
        })
        # Fix output template for audio
        opts["outtmpl"] = os.path.join(output_dir, "%(title).120s [%(id)s].%(ext)s")
    elif quality:
        opts["format"] = f"bestvideo[height<={quality}]+bestaudio/best[height<={quality}]/best"
    else:
        opts["format"] = "bestvideo+bestaudio/best"

    try:
        with yt_dlp.YoutubeDL(opts) as ydl:
            print(f"\nFetching info for: {url}")
            info = ydl.extract_info(url, download=False)

            if info is None:
                print("ERROR: Could not extract video info.")
                return None

            title = info.get("title", "Unknown")
            duration = info.get("duration")
            uploader = info.get("uploader", "Unknown")
            resolution = info.get("resolution", "N/A")

            print(f"\n  Title:      {title}")
            print(f"  Uploader:   {uploader}")
            if duration:
                mins, secs = divmod(int(duration), 60)
                hrs, mins = divmod(mins, 60)
                if hrs > 0:
                    print(f"  Duration:   {hrs}h {mins}m {secs}s")
                else:
                    print(f"  Duration:   {mins}m {secs}s")
            print(f"  Resolution: {resolution}")
            print(f"\nDownloading...")

            # Actually download
            ydl.download([url])

            # Figure out the filename
            filename = ydl.prepare_filename(info)
            if audio_only:
                filename = os.path.splitext(filename)[0] + ".mp3"

            # Check common extensions if file not found
            if not os.path.exists(filename):
                base = os.path.splitext(filename)[0]
                for ext in [".mp4", ".mkv", ".webm", ".mp3", ".m4a", ".opus"]:
                    if os.path.exists(base + ext):
                        filename = base + ext
                        break

            if os.path.exists(filename):
                size = os.path.getsize(filename)
                print(f"\n  Saved to: {filename}")
                print(f"  Size:     {progress._fmt_size(size)}")
                return filename
            else:
                # File may have been saved with sanitized name, find it
                files = sorted(
                    [os.path.join(output_dir, f) for f in os.listdir(output_dir)],
                    key=os.path.getmtime,
                    reverse=True,
                )
                if files:
                    newest = files[0]
                    size = os.path.getsize(newest)
                    print(f"\n  Saved to: {newest}")
                    print(f"  Size:     {progress._fmt_size(size)}")
                    return newest

                print("\n  Download completed but could not locate file.")
                return None

    except yt_dlp.utils.DownloadError as e:
        print(f"\nDOWNLOAD ERROR: {e}")
        return None
    except Exception as e:
        print(f"\nERROR: {e}")
        return None


def list_formats(url):
    """List all available formats for a URL."""
    opts = {
        "quiet": True,
        "no_warnings": True,
    }
    with yt_dlp.YoutubeDL(opts) as ydl:
        info = ydl.extract_info(url, download=False)
        if not info:
            print("Could not fetch video info.")
            return

        title = info.get("title", "Unknown")
        print(f"\nFormats for: {title}\n")
        print(f"{'ID':<12} {'EXT':<6} {'RESOLUTION':<14} {'SIZE':<10} {'NOTE'}")
        print("-" * 65)

        for f in info.get("formats", []):
            fid = f.get("format_id", "?")
            ext = f.get("ext", "?")
            res = f.get("resolution", "N/A")
            size = f.get("filesize") or f.get("filesize_approx")
            size_str = DownloadProgress._fmt_size(size) if size else "?"
            note = f.get("format_note", "")
            print(f"{fid:<12} {ext:<6} {res:<14} {size_str:<10} {note}")


def main():
    parser = argparse.ArgumentParser(
        description="Download videos from URLs. Supports YouTube, Twitter/X, TikTok, Instagram, Reddit, Vimeo, and 1000+ more sites.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s "https://www.youtube.com/watch?v=VIDEO_ID"
  %(prog)s "https://twitter.com/user/status/123456" -o ~/Downloads
  %(prog)s "https://www.tiktok.com/@user/video/123" --quality 720
  %(prog)s "https://www.instagram.com/reel/ABC123/" --audio-only
  %(prog)s "https://www.reddit.com/r/funny/comments/abc/title/"
  %(prog)s "URL" --list-formats
  %(prog)s "URL" -f "bestvideo[height<=1080]+bestaudio"
        """,
    )

    parser.add_argument("url", help="Video URL to download")
    parser.add_argument(
        "-o", "--output-dir",
        default="./downloads",
        help="Output directory (default: ./downloads)",
    )
    parser.add_argument(
        "-q", "--quality",
        type=int,
        choices=[360, 480, 720, 1080, 1440, 2160],
        help="Max video quality/height (e.g. 720, 1080)",
    )
    parser.add_argument(
        "-a", "--audio-only",
        action="store_true",
        help="Download audio only (saves as MP3)",
    )
    parser.add_argument(
        "-f", "--format",
        dest="format_str",
        help="Custom yt-dlp format string (advanced)",
    )
    parser.add_argument(
        "-l", "--list-formats",
        action="store_true",
        help="List available formats without downloading",
    )
    parser.add_argument(
        "-i", "--info",
        action="store_true",
        help="Show video info without downloading",
    )

    args = parser.parse_args()

    print("=" * 50)
    print("  Video Downloader")
    print("=" * 50)

    if args.list_formats:
        list_formats(args.url)
        return

    if args.info:
        info = get_info(args.url)
        if info:
            print(f"\n  Title:      {info.get('title', 'N/A')}")
            print(f"  Uploader:   {info.get('uploader', 'N/A')}")
            print(f"  URL:        {info.get('webpage_url', 'N/A')}")
            duration = info.get("duration")
            if duration:
                mins, secs = divmod(int(duration), 60)
                hrs, mins = divmod(mins, 60)
                if hrs:
                    print(f"  Duration:   {hrs}h {mins}m {secs}s")
                else:
                    print(f"  Duration:   {mins}m {secs}s")
            print(f"  Resolution: {info.get('resolution', 'N/A')}")
            print(f"  Views:      {info.get('view_count', 'N/A')}")
            print(f"  Likes:      {info.get('like_count', 'N/A')}")
            desc = info.get("description", "")
            if desc:
                print(f"  Description: {desc[:200]}{'...' if len(desc) > 200 else ''}")
        else:
            print("Could not fetch video info.")
        return

    result = download(
        url=args.url,
        output_dir=args.output_dir,
        quality=args.quality,
        audio_only=args.audio_only,
        format_str=args.format_str,
    )

    if result:
        print(f"\nSuccess!")
    else:
        print(f"\nFailed to download video.")
        sys.exit(1)


if __name__ == "__main__":
    main()
