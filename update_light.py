#!/usr/bin/env python3
"""Light update: check channels for new videos, then check only new descriptions."""

from fetch_youtube_videos import update_channels
from filter_chlupankoruse import OUTPUT_FILE, update_chlupankoruse_list


def main() -> None:
    print("=" * 60)
    print("LIGHT UPDATE")
    print("=" * 60)
    print("1. Check all channels for new videos (3 RSS requests)")
    print("2. Check descriptions only for videos not yet in cache")
    print()

    print("Step 1: Channel update")
    print("-" * 40)
    update_channels(force_full=False)

    print()
    print("Step 2: Hashtag filter")
    print("-" * 40)
    matching, newly_added, checked = update_chlupankoruse_list(force_recheck=False)

    print()
    print("=" * 60)
    print("DONE")
    print("=" * 60)
    print(f"Descriptions checked: {checked}")
    if newly_added:
        print(f"New videos added to list: {len(newly_added)}")
        for video in newly_added:
            print(f"  [{video['channel']}] {video['title']}")
    else:
        print("No new videos added to the list.")
    print(f"Total in {OUTPUT_FILE}: {len(matching)}")


if __name__ == "__main__":
    main()
