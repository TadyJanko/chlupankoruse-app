# Chlupánkoruše

Tracks YouTube videos from three Czech fitness channels and lists those containing `#chlupankoruse` in the description.

**Channels:** Tady Jánko · Chlupak · Honza Jiruše

## Setup

```bash
python3.12 -m venv .venv312
source .venv312/bin/activate
pip install -r requirements.txt
```

## Update video data

```bash
python update_light.py   # daily — new videos only (~seconds)
python update_full.py    # full rescan of all channels and descriptions
```

## Run the website

```bash
python app.py
```

Open [http://127.0.0.1:8080](http://127.0.0.1:8080) (port 8080 avoids macOS AirPlay on 5000).

## Scripts

| Script | Purpose |
|--------|---------|
| `fetch_youtube_videos.py` | Fetch/update channel video lists |
| `filter_chlupankoruse.py` | Check descriptions for `#chlupankoruse` |
| `update_light.py` | RSS update + incremental filter |
| `update_full.py` | Full channel fetch + full filter |
| `app.py` | Flask web app |
