"""
Posts a video as an Instagram Reel via the Meta Graph API (direct binary
upload — no public hosting needed).

Setup needed once (see the setup checklist for full detail):
  - Instagram account converted to Professional (Business/Creator), linked
    to a Facebook Page.
  - Meta Developer App with the Instagram product added.
  - A Page/IG access token with instagram_content_publish (Standard Access
    is enough since you're only posting to your own account).
  - secrets.json -> meta.page_access_token and meta.ig_user_id filled in.

Usage:
    python post_instagram.py <video.mp4> "<caption text>"
    python post_instagram.py <story.mp4> --story          (Instagram Story: vertical video, no caption; the API
                                                          cannot add link stickers - add one by hand in the app if wanted)
"""
import sys
import io
import time
import os

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")

import requests  # noqa: E402
from secrets_loader import load_secrets  # noqa: E402

GRAPH_VERSION = "v21.0"
GRAPH = f"https://graph.facebook.com/{GRAPH_VERSION}"


def main():
    args = sys.argv[1:]
    story = "--story" in args
    args = [a for a in args if a != "--story"]
    video_path = args[0]
    caption = args[1] if len(args) > 1 else ""
    secrets = load_secrets()["meta"]
    token = secrets["page_access_token"]
    ig_user_id = secrets["ig_user_id"]

    file_size = os.path.getsize(video_path)

    # 1. Create a resumable-upload container for a Reel (or a Story: no caption, no feed share).
    fields = {"media_type": "STORIES", "upload_type": "resumable", "access_token": token} if story else {
        "media_type": "REELS",
        "upload_type": "resumable",
        "caption": caption,
        "share_to_feed": "false",
        "access_token": token,
    }
    r = requests.post(f"{GRAPH}/{ig_user_id}/media", data=fields)
    if not r.ok:
        print("container failed:", r.status_code, r.text)
    r.raise_for_status()
    container_id = r.json()["id"]
    print(f"container created: {container_id}")

    # 2. Upload the video bytes directly to Meta's resumable-upload endpoint.
    with open(video_path, "rb") as f:
        video_bytes = f.read()

    upload_url = f"https://rupload.facebook.com/ig-api-upload/{GRAPH_VERSION}/{container_id}"
    r = requests.post(upload_url, headers={
        "Authorization": f"OAuth {token}",
        "offset": "0",
        "file_size": str(file_size),
        "Content-Type": "application/octet-stream",
    }, data=video_bytes)
    if not r.ok:
        print("upload failed:", r.status_code, r.text)
    r.raise_for_status()
    print("upload response:", r.text)

    # 3. Poll container status until Meta finishes processing the upload.
    for attempt in range(30):
        r = requests.get(f"{GRAPH}/{container_id}", params={
            "fields": "status_code,status",
            "access_token": token,
        })
        r.raise_for_status()
        status = r.json()
        print(f"status check {attempt}: {status}")
        if status.get("status_code") == "FINISHED":
            break
        if status.get("status_code") == "ERROR":
            print("FAILED: container reported ERROR")
            sys.exit(1)
        time.sleep(5)
    else:
        print("FAILED: timed out waiting for processing")
        sys.exit(1)

    # 4. Publish.
    r = requests.post(f"{GRAPH}/{ig_user_id}/media_publish", data={
        "creation_id": container_id,
        "access_token": token,
    })
    r.raise_for_status()
    print("published:", r.json())


if __name__ == "__main__":
    main()
