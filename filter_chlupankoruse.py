#!/usr/bin/env python3
"""Build a list of videos containing #chlupankoruse in the description."""

import argparse
import json
import os
import re
import time
from typing import Dict, List, Optional, Set, Tuple
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from fetch_youtube_videos import CHANNELS, load_videos

HASHTAG = "#chlupankoruse"
CACHE_FILE = "chlupankoruse_cache.json"
OUTPUT_FILE = "chlupankoruse_videos.txt"
TEST_OUTPUT_FILE = "chlupankoruse_videos_test.txt"
TEST_CACHE_FILE = "chlupankoruse_cache_test.json"
USER_AGENT = "Mozilla/5.0 (compatible; ChlupankoruseBot/1.0)"
REQUEST_DELAY_SEC = 1.0

DESCRIPTION_PATTERNS = (
    r'"shortDescription":"((?:\\.|[^"\\])*)"',
    r'"description":\{"simpleText":"((?:\\.|[^"\\])*)"',
)
PUBLISHED_PATTERNS = (
    r'"datePublished":"([^"]+)"',
    r'"publishDate":"([^"]+)"',
)


def load_cache(path: str) -> Dict[str, dict]:
    if not os.path.exists(path):
        return {}
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def save_cache(path: str, cache: Dict[str, dict]) -> None:
    with open(path, "w", encoding="utf-8") as f:
        json.dump(cache, f, ensure_ascii=False, indent=2)


def collect_channel_videos(
    channel_key: Optional[str] = None, limit: Optional[int] = None
) -> List[dict]:
    videos = []
    for channel in CHANNELS:
        if channel_key and channel.key != channel_key:
            continue

        channel_videos, _ = load_videos(channel.output_file)
        if limit is not None:
            channel_videos = channel_videos[:limit]

        for index, video in enumerate(channel_videos):
            video_id = video.get("id")
            if not video_id:
                continue
            videos.append(
                {
                    "id": video_id,
                    "title": video["title"],
                    "channel": channel.key,
                    "channel_name": channel.name,
                    "published": video.get("published", ""),
                    "list_index": index,
                }
            )
    return videos


def has_hashtag(description: str) -> bool:
    return HASHTAG.lower() in description.lower()


def fetch_video_metadata(video_id: str) -> Tuple[Optional[str], Optional[str]]:
    """Fetch video description and publish date from the watch page."""
    url = f"https://www.youtube.com/watch?v={video_id}"
    request = Request(url, headers={"User-Agent": USER_AGENT})

    for attempt in range(3):
        try:
            with urlopen(request, timeout=30) as response:
                html = response.read().decode("utf-8", errors="replace")
            break
        except HTTPError as exc:
            if exc.code == 429 and attempt < 2:
                wait = 5 * (attempt + 1)
                print(f"  Rate limited on {video_id}, waiting {wait}s...")
                time.sleep(wait)
                continue
            print(f"  Failed to fetch {video_id}: {exc}")
            return None, None
        except Exception as exc:
            print(f"  Failed to fetch {video_id}: {exc}")
            return None, None
    else:
        return None, None

    description = None
    for pattern in DESCRIPTION_PATTERNS:
        match = re.search(pattern, html)
        if match:
            description = json.loads(f'"{match.group(1)}"')
            break

    published = None
    for pattern in PUBLISHED_PATTERNS:
        match = re.search(pattern, html)
        if match:
            published = match.group(1)
            break

    if description is None:
        print(f"  No description found for {video_id}")

    return description, published


def fetch_description(video_id: str) -> Optional[str]:
    description, _ = fetch_video_metadata(video_id)
    return description


def load_matching_ids(output_file: str) -> Set[str]:
    if not os.path.exists(output_file):
        return set()
    with open(output_file, encoding="utf-8") as f:
        data = json.load(f)
    if isinstance(data, list):
        return set()
    return {video["id"] for video in data.get("videos", []) if video.get("id")}


def build_chlupankoruse_list(
    force_recheck: bool = False,
    channel_key: Optional[str] = None,
    limit: Optional[int] = None,
    cache_file: str = CACHE_FILE,
    output_file: str = OUTPUT_FILE,
) -> Tuple[List[dict], List[dict], int]:
    previous_matching_ids = load_matching_ids(output_file)
    cache = {} if force_recheck else load_cache(cache_file)
    all_videos = collect_channel_videos(channel_key=channel_key, limit=limit)
    seen_ids: Set[str] = set()
    to_check = []

    for video in all_videos:
        video_id = video["id"]
        if video_id in seen_ids:
            continue
        seen_ids.add(video_id)
        if force_recheck or video_id not in cache:
            to_check.append(video)

    if to_check:
        label = "all" if force_recheck else "new"
        print(f"Checking descriptions for {len(to_check)} {label} video(s)...")
        for index, video in enumerate(to_check, start=1):
            description, published = fetch_video_metadata(video["id"])
            if description is None:
                if index < len(to_check):
                    time.sleep(REQUEST_DELAY_SEC)
                continue

            entry = {
                "has_hashtag": has_hashtag(description),
                "title": video["title"],
                "channel": video["channel"],
                "channel_name": video["channel_name"],
            }
            if published:
                entry["published"] = published
            elif video.get("published"):
                entry["published"] = video["published"]
            cache[video["id"]] = entry
            if index % 25 == 0 or index == len(to_check):
                print(f"  Checked {index}/{len(to_check)}")
            if index < len(to_check):
                time.sleep(REQUEST_DELAY_SEC)
    else:
        print("No videos to check.")

    save_cache(cache_file, cache)

    matching = []
    for video in all_videos:
        entry = cache.get(video["id"])
        if entry and entry.get("has_hashtag"):
            matching.append(
                {
                    "id": video["id"],
                    "title": entry.get("title") or video["title"],
                    "channel": entry.get("channel") or video["channel"],
                    "channel_name": entry.get("channel_name") or video["channel_name"],
                }
            )

    deduped = []
    seen = set()
    for video in matching:
        if video["id"] not in seen:
            seen.add(video["id"])
            deduped.append(video)

    newly_added = [video for video in deduped if video["id"] not in previous_matching_ids]

    with open(output_file, "w", encoding="utf-8") as f:
        json.dump({"hashtag": HASHTAG, "videos": deduped}, f, ensure_ascii=False, indent=2)

    return deduped, newly_added, len(to_check)


def update_chlupankoruse_list(
    force_recheck: bool = False,
    channel_key: Optional[str] = None,
) -> Tuple[List[dict], List[dict], int]:
    return build_chlupankoruse_list(force_recheck=force_recheck, channel_key=channel_key)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Build list of videos with #chlupankoruse in the description."
    )
    parser.add_argument(
        "--recheck",
        action="store_true",
        help="Re-check all video descriptions (ignores cache).",
    )
    parser.add_argument(
        "--test",
        action="store_true",
        help="Test mode: check only the first 10 videos from Tady Jánko.",
    )
    args = parser.parse_args()

    if args.test:
        print("Test mode: checking first 10 videos from Tady Jánko...")
        matching, newly_added, checked = build_chlupankoruse_list(
            force_recheck=True,
            channel_key="tadyjanko",
            limit=10,
            cache_file=TEST_CACHE_FILE,
            output_file=TEST_OUTPUT_FILE,
        )
        print(f"\nChecked {checked} video(s). Found {len(matching)} with {HASHTAG}:")
        for video in matching:
            print(f"  - {video['title']}")
        print(f"\nSaved to {TEST_OUTPUT_FILE}")
        return

    print(f"Building {OUTPUT_FILE}...")
    matching, newly_added, checked = build_chlupankoruse_list(force_recheck=args.recheck)

    print(f"\nChecked {checked} video(s).")
    if newly_added:
        print(f"Added {len(newly_added)} video(s) to {OUTPUT_FILE}:")
        for video in newly_added:
            print(f"  [{video['channel']}] {video['title']}")
    else:
        print("No new videos added to the list.")

    print(f"\nTotal: {len(matching)} video(s) with {HASHTAG} in {OUTPUT_FILE}")


if __name__ == "__main__":
    main()
