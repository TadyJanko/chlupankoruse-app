#!/usr/bin/env python3
"""Fetch or incrementally update video titles from YouTube channels."""

import argparse
import json
import os
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple
from urllib.request import urlopen

import certifi
import yt_dlp

os.environ.setdefault("SSL_CERT_FILE", certifi.where())

ATOM_NS = {"atom": "http://www.w3.org/2005/Atom", "yt": "http://www.youtube.com/xml/schemas/2015"}


@dataclass(frozen=True)
class Channel:
    key: str
    name: str
    url: str
    channel_id: str
    output_file: str


CHANNELS = [
    Channel(
        key="tadyjanko",
        name="Tady Jánko",
        url="https://www.youtube.com/@tadyjanko/videos",
        channel_id="UCaOBOinjKuZq284-Jy_OqBQ",
        output_file="tadyjanko_videos.txt",
    ),
    Channel(
        key="chlupak",
        name="Chlupak",
        url="https://www.youtube.com/@chlupakYouTube/videos",
        channel_id="UCgrcG2rf49ZujbKCohfpjYA",
        output_file="chlupak_videos.txt",
    ),
    Channel(
        key="honzajiruse",
        name="Honza Jiruše",
        url="https://www.youtube.com/@honzajiruse/videos",
        channel_id="UCD9EEGPGcSygNWsD83yMSKg",
        output_file="honzajiruse_videos.txt",
    ),
]

LEGACY_FILE = "video_titles.txt"


def rss_url(channel_id: str) -> str:
    return f"https://www.youtube.com/feeds/videos.xml?channel_id={channel_id}"


def load_videos(path: str) -> Tuple[List[Dict[str, str]], Optional[str]]:
    if not os.path.exists(path):
        return [], None

    with open(path, encoding="utf-8") as f:
        data = json.load(f)

    if isinstance(data, list):
        videos = [
            {"id": "", "title": title} if isinstance(title, str) else title
            for title in data
        ]
        return videos, None

    return data.get("videos", []), data.get("channel_id")


def save_videos(path: str, videos: List[Dict[str, str]], channel_id: str) -> None:
    with open(path, "w", encoding="utf-8") as f:
        json.dump({"channel_id": channel_id, "videos": videos}, f, ensure_ascii=False, indent=2)


def fetch_all_videos(channel_url: str) -> Tuple[List[Dict[str, str]], str]:
    ydl_opts = {
        "extract_flat": "in_playlist",
        "quiet": True,
        "skip_download": True,
        "ignoreerrors": True,
    }

    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(channel_url, download=False)

    channel_id = info.get("channel_id") or ""
    entries = info.get("entries") or []
    videos = []
    for entry in entries:
        if entry and entry.get("title"):
            videos.append({"id": entry.get("id") or "", "title": entry["title"]})
    return videos, channel_id


def fetch_recent_via_rss(channel_id: str) -> List[Dict[str, str]]:
    """Fetch up to 15 newest videos with a single RSS request."""
    with urlopen(rss_url(channel_id), timeout=30) as response:
        root = ET.fromstring(response.read())

    videos = []
    for entry in root.findall("atom:entry", ATOM_NS):
        video_id = entry.findtext("yt:videoId", default="", namespaces=ATOM_NS)
        title = entry.findtext("atom:title", default="", namespaces=ATOM_NS)
        if video_id and title:
            videos.append({"id": video_id, "title": title})
    return videos


def update_videos(
    existing: List[Dict[str, str]], recent: List[Dict[str, str]]
) -> Tuple[List[Dict[str, str]], List[Dict[str, str]]]:
    rss_by_title = {video["title"]: video["id"] for video in recent}
    for video in existing:
        if not video.get("id") and video["title"] in rss_by_title:
            video["id"] = rss_by_title[video["title"]]

    known_ids = {video["id"] for video in existing if video.get("id")}
    known_titles = {video["title"] for video in existing}

    new_videos = []
    for video in recent:
        if video["id"] in known_ids or video["title"] in known_titles:
            break
        new_videos.append(video)

    if not new_videos:
        return existing, []

    return new_videos + existing, new_videos


def migrate_legacy_file(channel: Channel) -> bool:
    """Migrate old single-channel file into tadyjanko output. Returns True if migrated."""
    if channel.key != "tadyjanko":
        return False
    if os.path.exists(channel.output_file) or not os.path.exists(LEGACY_FILE):
        return False

    existing, _ = load_videos(LEGACY_FILE)
    if existing:
        save_videos(channel.output_file, existing, channel.channel_id)
        print(f"Migrated {LEGACY_FILE} -> {channel.output_file}")
        return True
    return False


def process_channel(channel: Channel, force_full: bool) -> None:
    migrate_legacy_file(channel)

    print(f"\n{'=' * 60}")
    print(f"{channel.name} ({channel.key})")
    print(f"{'=' * 60}")

    existing, stored_channel_id = load_videos(channel.output_file)
    channel_id = stored_channel_id or channel.channel_id

    if force_full or not existing:
        print(f"Full fetch from {channel.url}...")
        videos, fetched_channel_id = fetch_all_videos(channel.url)
        channel_id = fetched_channel_id or channel_id
        print(f"Found {len(videos)} videos.")
        save_videos(channel.output_file, videos, channel_id)
        print(f"Saved to {channel.output_file}")
        return

    print(f"Checking for new videos via RSS (1 request)...")
    recent = fetch_recent_via_rss(channel_id)
    videos, new_videos = update_videos(existing, recent)

    if new_videos:
        print(f"Added {len(new_videos)} new video(s):")
        for video in new_videos:
            print(f"  - {video['title']}")
    else:
        print("No new videos.")

    save_videos(channel.output_file, videos, channel_id)
    print(f"Total: {len(videos)} videos in {channel.output_file}")


def update_channels(force_full: bool = False, channel_key: Optional[str] = None) -> None:
    channels = [ch for ch in CHANNELS if not channel_key or ch.key == channel_key]
    for channel in channels:
        process_channel(channel, force_full=force_full)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Fetch or update video titles for configured YouTube channels."
    )
    parser.add_argument(
        "--full",
        action="store_true",
        help="Force full fetch for all channels via yt-dlp.",
    )
    parser.add_argument(
        "--channel",
        choices=[channel.key for channel in CHANNELS],
        help="Process only this channel (default: all).",
    )
    args = parser.parse_args()
    update_channels(force_full=args.full, channel_key=args.channel)


if __name__ == "__main__":
    main()
