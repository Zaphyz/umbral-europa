# Umbral de Europa — automated posting

Posting pipeline for the fundraiser supporting Ukraine's defenders (EN https://4fund.com/rr7a3j · ES https://4fund.com/es/rr7a3j).
Files dropped in the shared Google Drive folder are prepared and published to YouTube, Instagram, the Facebook Page and Bluesky,
routed by spoken language (English → personal accounts, Spanish → Umbral de Europa).

Status and open decisions: [`docs/status.md`](docs/status.md). Rules for Claude sessions: [`CLAUDE.md`](CLAUDE.md).

## Layout

| Path | Purpose |
|---|---|
| `pipeline/prepare_video.py` | Rotation fix, 1080×1920 H.264/AAC encode, burned-in title + donation line |
| `pipeline/channel_router.py` | Decides the language (speech → caption text → refuse) and the target accounts |
| `pipeline/campaign.py`, `campaign.json` | Standard post texts per platform and language (fundraiser link first) |
| `pipeline/post_youtube.py`, `post_instagram.py`, `post_facebook.py`, `post_bluesky.py` | One poster per platform, each runnable on its own |
| `pipeline/run_daily.py` | Current orchestrator for one clip (prepare once, post everywhere, per-platform summary). To be replaced by the inbox process |
| `pipeline/schedule_time.py` | Scheduled times (must carry a UTC offset) |
| `pipeline/secrets_loader.py` | Where credentials, ffmpeg and the font are found (env vars; see the module docstring) |
| `site/` | Draft homepage + privacy policy needed to publish the Google OAuth app |

## Setup

```
pip install -r pipeline/requirements.txt     # plus ffmpeg on PATH (or FFMPEG_PATH / FFPROBE_PATH)
```
Credentials: `pipeline/secrets.example.json` explains the layout. Use either `UMBRAL_SECRETS_JSON` (cloud) or files in `UMBRAL_SECRETS_DIR`.
Nothing secret is ever committed.
