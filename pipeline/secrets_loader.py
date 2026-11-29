"""Where credentials and external tools are found, so the same code runs on the Windows PC and in a cloud session.

Credentials (never committed, see .gitignore):
  UMBRAL_SECRETS_JSON  the whole secrets.json content as one JSON string (cloud environments), or
  UMBRAL_SECRETS_DIR   folder holding secrets.json, client_secret.json and youtube_token_*.json
                       (default: this pipeline/ folder, the old local layout).
Tools:
  FFMPEG_PATH / FFPROBE_PATH  explicit binaries; otherwise whatever is on PATH.
  UMBRAL_FONT                 bold TTF for burned-in text; otherwise Arial Bold (Windows) or DejaVu Sans Bold (Linux).
"""
import json
import os
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).parent
SECRETS_DIR = Path(os.environ.get("UMBRAL_SECRETS_DIR") or HERE)


def load_secrets():
    raw = os.environ.get("UMBRAL_SECRETS_JSON")
    if raw:
        return json.loads(raw)
    path = SECRETS_DIR / "secrets.json"
    if not path.exists():
        print(f"Missing {path}. Copy secrets.example.json to secrets.json and fill in your real credentials there, "
              f"or set UMBRAL_SECRETS_JSON / UMBRAL_SECRETS_DIR.")
        sys.exit(1)
    return json.loads(path.read_text(encoding="utf-8"))


def _tool(name):
    return os.environ.get(f"{name.upper()}_PATH") or shutil.which(name) or name


FFMPEG = _tool("ffmpeg")
FFPROBE = _tool("ffprobe")

_FONT_CANDIDATES = [
    r"C:\Windows\Fonts\arialbd.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/dejavu/DejaVuSans-Bold.ttf",
]


def font_file():
    """Bold font path, escaped for an ffmpeg drawtext fontfile='...' value."""
    path = os.environ.get("UMBRAL_FONT") or next((p for p in _FONT_CANDIDATES if Path(p).exists()), _FONT_CANDIDATES[0])
    return path.replace("\\", "/").replace(":", "\\:")
