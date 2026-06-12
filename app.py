#!/usr/bin/env python3
"""Web app listing all #chlupankoruse videos from tracked YouTube channels."""

import os
from datetime import datetime
from functools import wraps
from typing import Optional

from flask import Flask, redirect, render_template, request, session, url_for

from fetch_youtube_videos import CHANNELS
from filter_chlupankoruse import CACHE_FILE, collect_channel_videos, load_cache
from update_full import run_full_update
from update_light import run_light_update

app = Flask(
    __name__,
    template_folder=os.path.join(os.path.dirname(os.path.abspath(__file__)), "templates"),
)
app.secret_key = "chlupankoruse-admin-session"

ADMIN_PASSWORD = "pavlisovoperko"
CHANNEL_LABELS = {channel.key: channel.name for channel in CHANNELS}


def admin_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not session.get("admin"):
            return redirect(url_for("admin"))
        return view(*args, **kwargs)

    return wrapped


def parse_published(value: str) -> Optional[datetime]:
    if not value:
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None


def format_published_cz(value: str) -> str:
    published = parse_published(value)
    if not published:
        return ""
    return f"{published.day}. {published.month}. {published.year}"


def enrich_video(video: dict, entry: dict) -> dict:
    video_id = video["id"]
    channel = video.get("channel", "")
    published = entry.get("published") or video.get("published") or ""
    return {
        "id": video_id,
        "title": entry.get("title") or video["title"],
        "channel": entry.get("channel") or channel,
        "channel_name": entry.get("channel_name") or video.get("channel_name"),
        "published": published,
        "list_index": video.get("list_index", 999999),
        "url": f"https://www.youtube.com/watch?v={video_id}",
        "thumbnail": f"https://img.youtube.com/vi/{video_id}/mqdefault.jpg",
        "channel_label": entry.get("channel_name")
        or video.get("channel_name")
        or CHANNEL_LABELS.get(channel, channel),
        "published_label": format_published_cz(published),
    }


def sort_videos_chronologically(videos: list) -> list:
    """Newest first; fall back to channel list position when publish date is missing."""

    def sort_key(video: dict) -> tuple:
        published = parse_published(video.get("published", ""))
        if published:
            return (published.timestamp(), video.get("id", ""))
        return (0.0, str(-video.get("list_index", 999999)))

    return sorted(videos, key=sort_key, reverse=True)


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

    return sort_videos_chronologically(matching)


@app.route("/")
def index():
    videos = load_videos()
    return render_template(
        "index.html",
        videos=videos,
        total=len(videos),
    )


@app.route("/admin", methods=["GET", "POST"])
def admin():
    if session.get("admin"):
        return redirect(url_for("admin_dashboard"))

    error = None
    if request.method == "POST":
        if request.form.get("password") == ADMIN_PASSWORD:
            session["admin"] = True
            return redirect(url_for("admin_dashboard"))
        error = "Špatné heslo."

    return render_template("admin_login.html", error=error)


@app.route("/admin/logout")
def admin_logout():
    session.pop("admin", None)
    return redirect(url_for("admin"))


@app.route("/admin/dashboard")
@admin_required
def admin_dashboard():
    return render_template(
        "admin_dashboard.html",
        total=len(load_videos()),
        last_result=session.pop("last_result", None),
    )


@app.route("/admin/update/light", methods=["POST"])
@admin_required
def admin_update_light():
    result = run_light_update()
    session["last_result"] = result
    return redirect(url_for("admin_dashboard"))


@app.route("/admin/update/full", methods=["POST"])
@admin_required
def admin_update_full():
    result = run_full_update()
    session["last_result"] = result
    return redirect(url_for("admin_dashboard"))


if __name__ == "__main__":
    port = 8080
    print(f"Open http://127.0.0.1:{port} in your browser")
    app.run(debug=True, host="127.0.0.1", port=port, use_reloader=False)
