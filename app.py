#!/usr/bin/env python3
"""Web app listing all #chlupankoruse videos from tracked YouTube channels."""

import os
from collections import OrderedDict

from flask import Flask, render_template

from fetch_youtube_videos import CHANNELS
from filter_chlupankoruse import CACHE_FILE, collect_channel_videos, load_cache

app = Flask(
    __name__,
    template_folder=os.path.join(os.path.dirname(os.path.abspath(__file__)), "templates"),
)

CHANNEL_ORDER = [channel.key for channel in CHANNELS]
CHANNEL_LABELS = {channel.key: channel.name for channel in CHANNELS}


def enrich_video(video: dict, entry: dict) -> dict:
    video_id = video["id"]
    channel = video.get("channel", "")
    return {
        "id": video_id,
        "title": entry.get("title") or video["title"],
        "channel": entry.get("channel") or channel,
        "channel_name": entry.get("channel_name") or video.get("channel_name"),
        "url": f"https://www.youtube.com/watch?v={video_id}",
        "thumbnail": f"https://img.youtube.com/vi/{video_id}/mqdefault.jpg",
        "channel_label": entry.get("channel_name")
        or video.get("channel_name")
        or CHANNEL_LABELS.get(channel, channel),
    }


def load_videos() -> list:
    """All videos with #chlupankoruse found in the description cache."""
    cache_path = os.path.join(os.path.dirname(__file__), CACHE_FILE)
    cache = load_cache(cache_path)
    all_videos = collect_channel_videos()

    matching = []
    seen = set()
    for video in all_videos:
        video_id = video["id"]
        if video_id in seen:
            continue
        seen.add(video_id)

        entry = cache.get(video_id)
        if entry and entry.get("has_hashtag"):
            matching.append(enrich_video(video, entry))

    return matching


def group_by_channel(videos: list) -> OrderedDict:
    groups = OrderedDict((key, []) for key in CHANNEL_ORDER)
    groups["other"] = []

    for video in videos:
        channel = video.get("channel", "")
        if channel in groups:
            groups[channel].append(video)
        else:
            groups["other"].append(video)

    return OrderedDict((key, items) for key, items in groups.items() if items)


@app.route("/")
def index():
    videos = load_videos()
    grouped = group_by_channel(videos)
    return render_template(
        "index.html",
        videos=videos,
        grouped=grouped,
        channel_labels=CHANNEL_LABELS,
        total=len(videos),
    )


if __name__ == "__main__":
    port = 8080
    print(f"Open http://127.0.0.1:{port} in your browser")
    app.run(debug=True, host="127.0.0.1", port=port, use_reloader=False)
