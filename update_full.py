#!/usr/bin/env python3
"""Full update: fetch all videos from all channels and re-check every description."""

from fetch_youtube_videos import update_channels
from filter_chlupankoruse import OUTPUT_FILE, update_chlupankoruse_list


def main() -> None:
    print("=" * 60)
    print("FULL UPDATE")
    print("=" * 60)
    print("1. Fetch all videos from all channels (yt-dlp, many requests)")
    print("2. Re-check every video description for #chlupankoruse")
    print()
    print("This may take a while.")
    print()

    print("Step 1: Full channel fetch")
    print("-" * 40)
    update_channels(force_full=True)

    print()
    print("Step 2: Full hashtag scan")
    print("-" * 40)
    matching, newly_added, checked = update_chlupankoruse_list(force_recheck=True)

    print()
    print("=" * 60)
    print("DONE")
    print("=" * 60)
    print(f"Descriptions checked: {checked}")
    print(f"Videos with #chlupankoruse: {len(matching)}")
    print(f"Saved to {OUTPUT_FILE}")


if __name__ == "__main__":
    main()
