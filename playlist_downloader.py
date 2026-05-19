#!/usr/bin/env python3
"""
Unified Playlist Downloader - YouTube & Apple Music

Downloads audio/video from YouTube playlists directly via yt-dlp.
For Apple Music playlists, scrapes track metadata then finds and downloads
each track from YouTube.

Requirements:
    pip install yt-dlp requests beautifulsoup4 lxml

Usage:
    python playlist_downloader.py <URL> [options]
"""

import argparse
import json
import re
import sys
import time
from pathlib import Path

import requests
import yt_dlp
from bs4 import BeautifulSoup


# ---------------------------------------------------------------------------
# Platform detection
# ---------------------------------------------------------------------------

def detect_platform(url: str) -> str:
    """Return 'youtube' or 'apple_music', or raise ValueError."""
    if "youtube.com" in url or "youtu.be" in url:
        return "youtube"
    if "music.apple.com" in url:
        return "apple_music"
    raise ValueError(
        "Unsupported URL. Only YouTube playlist URLs and Apple Music playlist URLs are supported."
    )


# ---------------------------------------------------------------------------
# yt-dlp option builders
# ---------------------------------------------------------------------------

def _ydl_opts_audio(output_template: str, audio_quality: str = "192") -> dict:
    return {
        "format": "bestaudio/best",
        "outtmpl": output_template,
        "postprocessors": [
            {
                "key": "FFmpegExtractAudio",
                "preferredcodec": "mp3",
                "preferredquality": audio_quality,
            }
        ],
        "ignoreerrors": True,
        "quiet": False,
        "no_warnings": False,
    }


def _ydl_opts_video(output_template: str) -> dict:
    return {
        "format": "bestvideo+bestaudio/best",
        "outtmpl": output_template,
        "merge_output_format": "mp4",
        "ignoreerrors": True,
        "quiet": False,
        "no_warnings": False,
    }


# ---------------------------------------------------------------------------
# YouTube downloader
# ---------------------------------------------------------------------------

def download_youtube_playlist(url: str, output_dir: str, audio_only: bool = True) -> None:
    """Download every video in a YouTube playlist using yt-dlp."""
    output_template = str(Path(output_dir) / "%(playlist_index)s - %(title)s.%(ext)s")
    opts = _ydl_opts_audio(output_template) if audio_only else _ydl_opts_video(output_template)

    with yt_dlp.YoutubeDL(opts) as ydl:
        ydl.download([url])


# ---------------------------------------------------------------------------
# Apple Music scraper
# ---------------------------------------------------------------------------

_AM_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "en-US,en;q=0.9",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
}


def _tracks_from_json_ld(soup: BeautifulSoup) -> list[dict]:
    """Extract tracks from JSON-LD structured data embedded in the Apple Music page."""
    for script in soup.find_all("script", type="application/ld+json"):
        try:
            data = json.loads(script.string or "")
            if isinstance(data, list):
                data = next((d for d in data if d.get("@type") == "MusicPlaylist"), None)
                if not data:
                    continue
            if data.get("@type") != "MusicPlaylist":
                continue

            tracks = []
            for item in data.get("track", []):
                title = item.get("name", "").strip()
                by_artist = item.get("byArtist", {})
                if isinstance(by_artist, list):
                    artist = by_artist[0].get("name", "").strip() if by_artist else ""
                else:
                    artist = by_artist.get("name", "").strip()
                if title:
                    tracks.append({"title": title, "artist": artist})

            if tracks:
                return tracks
        except (json.JSONDecodeError, AttributeError):
            continue
    return []


def _tracks_from_shoebox(soup: BeautifulSoup) -> list[dict]:
    """Extract tracks from Apple Music's embedded shoebox JSON cache."""
    tracks: list[dict] = []

    for script in soup.find_all("script", id="shoebox-media-api-cache-amp-music"):
        try:
            data = json.loads(script.string or "")

            def _walk(obj: object) -> None:
                if isinstance(obj, dict):
                    if obj.get("type") == "songs":
                        attrs = obj.get("attributes", {})
                        title = attrs.get("name", "").strip()
                        artist = attrs.get("artistName", "").strip()
                        if title:
                            tracks.append({"title": title, "artist": artist})
                    for v in obj.values():
                        _walk(v)
                elif isinstance(obj, list):
                    for item in obj:
                        _walk(item)

            _walk(data)
            if tracks:
                return tracks
        except (json.JSONDecodeError, AttributeError):
            continue
    return []


def get_apple_music_tracks(url: str) -> list[dict]:
    """
    Fetch an Apple Music playlist page and return track metadata.
    Returns a list of dicts: [{"title": str, "artist": str}, ...]
    """
    response = requests.get(url, headers=_AM_HEADERS, timeout=30)
    response.raise_for_status()
    soup = BeautifulSoup(response.text, "lxml")

    tracks = _tracks_from_json_ld(soup)
    if not tracks:
        tracks = _tracks_from_shoebox(soup)
    return tracks


# ---------------------------------------------------------------------------
# YouTube search helper (used for Apple Music tracks)
# ---------------------------------------------------------------------------

def search_youtube(title: str, artist: str) -> str | None:
    """Search YouTube for a track and return the first result URL."""
    query = f"{artist} - {title} official audio" if artist else f"{title} official audio"
    opts = {"quiet": True, "no_warnings": True, "extract_flat": True}

    with yt_dlp.YoutubeDL(opts) as ydl:
        try:
            result = ydl.extract_info(f"ytsearch1:{query}", download=False)
            if result and result.get("entries"):
                entry = result["entries"][0]
                if entry and entry.get("id"):
                    return f"https://www.youtube.com/watch?v={entry['id']}"
        except Exception:
            pass
    return None


# ---------------------------------------------------------------------------
# Apple Music playlist downloader
# ---------------------------------------------------------------------------

def _safe_filename(name: str) -> str:
    return re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", name).strip()


def download_apple_music_playlist(url: str, output_dir: str) -> None:
    """
    Download an Apple Music playlist:
    1. Scrape the playlist page for track metadata.
    2. Search YouTube for each track.
    3. Download each track as MP3 via yt-dlp.
    """
    print("Fetching Apple Music playlist metadata...")
    tracks = get_apple_music_tracks(url)

    if not tracks:
        print(
            "\nNo tracks found. Apple Music pages require JavaScript, which means the server\n"
            "may not have returned all track data in the initial HTML response.\n"
            "\nTips:\n"
            "  - Ensure the playlist is set to public.\n"
            "  - Try running the script again (results can vary by region/cache).\n"
        )
        sys.exit(1)

    print(f"Found {len(tracks)} tracks. Downloading via YouTube...\n")
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)

    failed: list[str] = []

    for i, track in enumerate(tracks, 1):
        title = track["title"]
        artist = track["artist"]
        label = f"{artist} - {title}" if artist else title

        print(f"[{i}/{len(tracks)}] {label}")

        yt_url = search_youtube(title, artist)
        if not yt_url:
            print(f"  Could not find on YouTube — skipping.\n")
            failed.append(label)
            continue

        print(f"  {yt_url}")
        safe_name = _safe_filename(f"{i:03d} - {label}")
        output_template = str(output_path / f"{safe_name}.%(ext)s")
        opts = _ydl_opts_audio(output_template)

        with yt_dlp.YoutubeDL(opts) as ydl:
            try:
                ydl.download([yt_url])
            except Exception as exc:
                print(f"  Download error: {exc}")
                failed.append(label)

        time.sleep(1)  # polite delay between requests
        print()

    if failed:
        print(f"\nFailed to download {len(failed)} track(s):")
        for name in failed:
            print(f"  - {name}")
    else:
        print("\nAll tracks downloaded successfully.")


# ---------------------------------------------------------------------------
# CLI entry point
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(
        prog="playlist_downloader",
        description="Download playlists from YouTube or Apple Music.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
examples:
  # YouTube playlist — download as MP3
  python playlist_downloader.py "https://youtube.com/playlist?list=PLxxxx" -o ~/Music

  # YouTube playlist — download as MP4 video
  python playlist_downloader.py "https://youtube.com/playlist?list=PLxxxx" --video -o ~/Videos

  # Apple Music playlist — finds each track on YouTube, downloads as MP3
  python playlist_downloader.py "https://music.apple.com/us/playlist/my-list/pl.xxxx" -o ~/Music
""",
    )
    parser.add_argument("url", help="YouTube playlist URL or Apple Music playlist URL")
    parser.add_argument(
        "-o", "--output",
        default="downloads",
        metavar="DIR",
        help="Output directory (default: downloads)",
    )
    parser.add_argument(
        "--video",
        action="store_true",
        help="Download video (MP4) instead of audio only — YouTube playlists only",
    )

    args = parser.parse_args()

    try:
        platform = detect_platform(args.url)
    except ValueError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        sys.exit(1)

    output_dir = args.output
    Path(output_dir).mkdir(parents=True, exist_ok=True)

    mode = "video (MP4)" if (args.video and platform == "youtube") else "audio (MP3)"
    print(f"Source : {platform.replace('_', ' ').title()}")
    print(f"Output : {output_dir}")
    print(f"Mode   : {mode}")
    print("-" * 50)

    if platform == "youtube":
        download_youtube_playlist(args.url, output_dir, audio_only=not args.video)
    else:
        if args.video:
            print("Note: --video is ignored for Apple Music (audio-only output).")
        download_apple_music_playlist(args.url, output_dir)


if __name__ == "__main__":
    main()
