r"""Writes the UMBRAL_CREDENTIALS bundle (one JSON object {file name: content}) to stdout, for the GitHub secret.

Usage (Windows, on the owner's PC; the value goes straight to the clipboard and is never shown):
    python bundle_credentials.py "E:\Windows user data\Desktop\VibeDev\UmbralEuropa\pipeline\daily_post" | clip
Then paste it as the value of the repository secret UMBRAL_CREDENTIALS and clear the clipboard.
Run it again whenever a credential changes (e.g. after `post_youtube.py --authorize`).
"""
import json
import sys
from pathlib import Path

from secrets_loader import CREDENTIAL_FILES

folder = Path(sys.argv[1] if len(sys.argv) > 1 else ".")
missing = [n for n in CREDENTIAL_FILES if not (folder / n).exists()]
if missing:
    sys.exit(f"missing in {folder}: {', '.join(missing)}")
bundle = {n: json.loads((folder / n).read_text(encoding="utf-8")) for n in CREDENTIAL_FILES}
sys.stdout.write(json.dumps(bundle, ensure_ascii=True, separators=(",", ":")))
