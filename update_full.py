#!/usr/bin/env python3
"""Full update: fetch all videos from all channels and re-check every description."""

import io
from contextlib import redirect_stdout
from typing import Dict, List

from fetch_youtube_videos import update_channels
from filter_chlupankoruse import OUTPUT_FILE, update_chlupankoruse_list


def run_full_update() -> Dict[str, object]:
    """Run full update and return a summary for CLI or admin UI."""
    log = io.StringIO()
    with redirect_stdout(log):
        print("Step 1: Full channel fetch (yt-dlp)")
        update_channels(force_full=True)
        print()
        print("Step 2: Full hashtag scan")
        matching, newly_added, checked = update_chlupankoruse_list(force_recheck=True)

    return {
        "kind": "full",
        "checked": checked,
        "newly_added": newly_added,
        "total": len(matching),
        "output_file": OUTPUT_FILE,
        "log": log.getvalue(),
    }


def main() -> None:
    print("=" * 60)
    print("FULL UPDATE")
    print("=" * 60)
    print("1. Fetch all videos from all channels (yt-dlp, many requests)")
    print("2. Re-check every video description for #chlupankoruse")
    print()
    print("This may take a while.")
    print()

    result = run_full_update()

    print(result["log"])
    print()
    print("=" * 60)
    print("DONE")
    print("=" * 60)
    print(f"Descriptions checked: {result['checked']}")
    print(f"Videos with #chlupankoruse: {result['total']}")
    print(f"Saved to {result['output_file']}")


if __name__ == "__main__":
    main()
