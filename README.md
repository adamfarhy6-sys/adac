# YouTube Video Downloader

A small Python CLI around [yt-dlp](https://github.com/yt-dlp/yt-dlp) for
downloading videos and audio from YouTube (and the hundreds of other sites
yt-dlp supports).

## Requirements

- Python 3.8+
- [ffmpeg](https://ffmpeg.org/download.html) on your `PATH` — required to
  merge the best video + audio streams, extract audio, and embed
  subtitles/thumbnails.
- `yt-dlp` (installed via `requirements.txt`)

Install ffmpeg:

```bash
# macOS
brew install ffmpeg

# Debian / Ubuntu
sudo apt install ffmpeg

# Windows (winget)
winget install Gyan.FFmpeg
```

## Setup

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

## Usage

```bash
# Best quality, merged to mp4, saved to ./downloads
python youtube_downloader.py "https://www.youtube.com/watch?v=dQw4w9WgXcQ"

# Cap resolution at 720p
python youtube_downloader.py -q 720 URL

# Audio only, as mp3
python youtube_downloader.py --audio URL

# Audio only, as m4a
python youtube_downloader.py --audio --audio-format m4a URL

# Full playlist
python youtube_downloader.py --playlist URL

# Subtitles (English, auto-generated OK) as .srt
python youtube_downloader.py --subs URL

# Other languages
python youtube_downloader.py --subs --sub-langs "en,es,fr" URL

# Embed thumbnail
python youtube_downloader.py --thumbnail URL

# Custom output dir
python youtube_downloader.py -o ~/Videos URL

# Age/region-gated — reuse your browser's cookies
python youtube_downloader.py --cookies-from-browser chrome URL
```

Run `python youtube_downloader.py --help` for the full flag list.

## Notes

- Default output template: `downloads/%(title)s [%(id)s].%(ext)s` — the video
  ID is included so duplicates don't overwrite each other.
- Downloads resume automatically if interrupted (`continuedl`) and retry
  flaky fragments up to 10 times.
- For a playlist, failed individual videos are logged but don't abort the run.
- yt-dlp works on many non-YouTube sites too; the same CLI will accept those
  URLs.

## Legal

Only download content you have the right to download. Respect the terms of
service of the sites you use this with and the copyright of the creators.
