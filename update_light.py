#!/usr/bin/env python3
"""Light update: check channels for new videos, then check only new descriptions."""

import io
from contextlib import redirect_stdout
from typing import Dict, List

from fetch_youtube_videos import update_channels
from filter_chlupankoruse import OUTPUT_FILE, update_chlupankoruse_list


def run_light_update() -> Dict[str, object]:
    """Run light update and return a summary for CLI or admin UI."""
    log = io.StringIO()
    with redirect_stdout(log):
        print("Step 1: Channel update (RSS)")
        update_channels(force_full=False)
        print()
        print("Step 2: Hashtag filter (new videos only)")
        matching, newly_added, checked = update_chlupankoruse_list(force_recheck=False)

    return {
        "kind": "light",
        "checked": checked,
        "newly_added": newly_added,
        "total": len(matching),
        "output_file": OUTPUT_FILE,
        "log": log.getvalue(),
    }


def main() -> None:
    print("=" * 60)
    print("LIGHT UPDATE")
    print("=" * 60)
    print("1. Check all channels for new videos (3 RSS requests)")
    print("2. Check descriptions only for videos not yet in cache")
    print()

    result = run_light_update()

    print(result["log"])
    print()
    print("=" * 60)
    print("DONE")
    print("=" * 60)
    print(f"Descriptions checked: {result['checked']}")
    newly_added: List[dict] = result["newly_added"]  # type: ignore[assignment]
    if newly_added:
        print(f"New videos added to list: {len(newly_added)}")
        for video in newly_added:
            print(f"  [{video['channel']}] {video['title']}")
    else:
        print("No new videos added to the list.")
    print(f"Total in {result['output_file']}: {result['total']}")


if __name__ == "__main__":
    main()
