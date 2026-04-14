#!/usr/bin/env python3
"""
YouTube video downloader built on yt-dlp.

Examples:
  # Download best available quality (video + audio, merged to mp4)
  python youtube_downloader.py "https://www.youtube.com/watch?v=dQw4w9WgXcQ"

  # Cap resolution at 720p
  python youtube_downloader.py -q 720 URL

  # Audio-only (mp3)
  python youtube_downloader.py --audio URL

  # Custom output directory
  python youtube_downloader.py -o ~/Videos URL

  # Download a playlist
  python youtube_downloader.py --playlist URL

  # Download subtitles (auto-generated fallback included)
  python youtube_downloader.py --subs URL
"""

from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path

try:
    import yt_dlp
except ImportError:
    sys.stderr.write(
        "yt-dlp is not installed. Install it with:\n"
        "    pip install -r requirements.txt\n"
        "or: pip install yt-dlp\n"
    )
    sys.exit(1)


def build_format_selector(max_height: int | None, audio_only: bool) -> str:
    """Build a yt-dlp format-selection string."""
    if audio_only:
        # Best audio stream; conversion to mp3 handled via postprocessor.
        return "bestaudio/best"

    if max_height is None:
        # Prefer an mp4 pair when available, otherwise fall back to best.
        return "bv*+ba/b"

    return (
        f"bv*[height<={max_height}]+ba/b[height<={max_height}]"
        "/bv*+ba/b"
    )


def build_ydl_options(args: argparse.Namespace) -> dict:
    outdir = Path(args.output).expanduser().resolve()
    outdir.mkdir(parents=True, exist_ok=True)

    opts: dict = {
        "format": build_format_selector(args.quality, args.audio),
        "outtmpl": str(outdir / "%(title)s [%(id)s].%(ext)s"),
        "noplaylist": not args.playlist,
        "ignoreerrors": args.playlist,  # keep going if one video in a playlist fails
        "restrictfilenames": False,
        "windowsfilenames": True,
        "continuedl": True,
        "retries": 10,
        "fragment_retries": 10,
        "concurrent_fragment_downloads": 4,
        "quiet": False,
        "no_warnings": False,
    }

    postprocessors: list[dict] = []

    if args.audio:
        postprocessors.append(
            {
                "key": "FFmpegExtractAudio",
                "preferredcodec": args.audio_format,
                "preferredquality": "0",  # best VBR
            }
        )
    else:
        # Merge video + audio into a single mp4 container when possible.
        opts["merge_output_format"] = "mp4"
        postprocessors.append(
            {
                "key": "FFmpegVideoRemuxer",
                "preferedformat": "mp4",
            }
        )

    if args.subs:
        opts["writesubtitles"] = True
        opts["writeautomaticsub"] = True
        opts["subtitleslangs"] = args.sub_langs.split(",")
        postprocessors.append(
            {"key": "FFmpegSubtitlesConvertor", "format": "srt"}
        )

    if args.thumbnail:
        opts["writethumbnail"] = True
        postprocessors.append({"key": "EmbedThumbnail"})

    # Always try to write useful metadata tags into the file.
    postprocessors.append({"key": "FFmpegMetadata"})

    opts["postprocessors"] = postprocessors

    if args.cookies:
        opts["cookiefile"] = args.cookies
    if args.cookies_from_browser:
        opts["cookiesfrombrowser"] = (args.cookies_from_browser,)

    return opts


def warn_if_ffmpeg_missing(args: argparse.Namespace) -> None:
    """Most non-trivial workflows need ffmpeg; tell the user up front."""
    if shutil.which("ffmpeg"):
        return
    needs_ffmpeg = args.audio or args.subs or args.thumbnail or args.quality is None
    if needs_ffmpeg:
        sys.stderr.write(
            "warning: ffmpeg not found on PATH. "
            "yt-dlp needs ffmpeg to merge video+audio, extract audio, or embed "
            "subtitles/thumbnails. Install ffmpeg (e.g. `sudo apt install ffmpeg`, "
            "`brew install ffmpeg`, or https://ffmpeg.org/download.html).\n"
        )


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Download YouTube videos (or audio) via yt-dlp.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    parser.add_argument(
        "urls",
        nargs="+",
        help="One or more YouTube video or playlist URLs.",
    )
    parser.add_argument(
        "-o",
        "--output",
        default="downloads",
        help="Output directory (default: ./downloads).",
    )
    parser.add_argument(
        "-q",
        "--quality",
        type=int,
        default=None,
        metavar="HEIGHT",
        help="Max video height in pixels, e.g. 1080, 720, 480. Omit for best.",
    )
    parser.add_argument(
        "-a",
        "--audio",
        action="store_true",
        help="Download audio only.",
    )
    parser.add_argument(
        "--audio-format",
        default="mp3",
        choices=["mp3", "m4a", "opus", "flac", "wav", "aac", "vorbis"],
        help="Audio codec to convert to when --audio is used (default: mp3).",
    )
    parser.add_argument(
        "--playlist",
        action="store_true",
        help="Download every video in the playlist (default: just the single video).",
    )
    parser.add_argument(
        "--subs",
        action="store_true",
        help="Download subtitles (including auto-generated) as .srt.",
    )
    parser.add_argument(
        "--sub-langs",
        default="en",
        help="Comma-separated subtitle languages (default: en).",
    )
    parser.add_argument(
        "--thumbnail",
        action="store_true",
        help="Embed the video thumbnail into the output file.",
    )
    parser.add_argument(
        "--cookies",
        help="Path to a Netscape-format cookies.txt (for age/region-gated videos).",
    )
    parser.add_argument(
        "--cookies-from-browser",
        help="Load cookies from a browser, e.g. chrome, firefox, edge, brave.",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    warn_if_ffmpeg_missing(args)

    opts = build_ydl_options(args)

    with yt_dlp.YoutubeDL(opts) as ydl:
        return ydl.download(args.urls)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        sys.stderr.write("\nAborted.\n")
        sys.exit(130)
