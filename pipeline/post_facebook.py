"""
Posts to the Facebook Page "Umbral de Europa" via the Meta Graph API (Page only — Facebook has no API for posting to a
personal profile). Now or SCHEDULED: Facebook itself publishes scheduled items, so nothing has to run on this machine
at that time (used for the backlog while the user is away; the personal profile is paused then).

Setup needed once:
  - A Facebook Page you administer.
  - Same Meta Developer App as Instagram, with pages_show_list,
    pages_read_engagement, pages_manage_posts (Standard Access covers your
    own Page).
  - secrets.json -> meta.page_id and meta.page_access_token filled in
    (this can be the SAME page_access_token used for post_instagram.py if
    it was generated with both the Instagram and Page permissions).

Usage:
    python post_facebook.py <video.mp4> "<description>" [--at 2026-10-15T18:00+03:00]   Reel (now or scheduled)
    python post_facebook.py --link <url> "<message>" [--at ...]                          link post, e.g. a YouTube announcement
    python post_facebook.py --list-scheduled                                             what is queued on the Page
"""
import argparse
import io
import os
import sys

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")

import requests  # noqa: E402
from secrets_loader import load_secrets  # noqa: E402
import schedule_time  # noqa: E402

GRAPH_VERSION = "v21.0"
GRAPH = f"https://graph.facebook.com/{GRAPH_VERSION}"
MAX_AHEAD_DAYS = int(os.environ.get("FB_MAX_AHEAD_DAYS", 29))  # Meta: scheduled Page posts 10 min to ~30 days ahead


def _check(r, what):
    if not r.ok:
        print(f"{what} failed:", r.status_code, r.text)
    r.raise_for_status()
    return r.json()


def post_reel(page_id, token, video_path, description, at=None):
    file_size = os.path.getsize(video_path)
    # 1. Start the upload session.
    start = _check(requests.post(f"{GRAPH}/{page_id}/video_reels", data={"upload_phase": "start", "access_token": token}),
                   "start")
    video_id, upload_url = start["video_id"], start["upload_url"]
    print(f"upload session started: video_id={video_id}")
    # 2. Upload the raw bytes.
    with open(video_path, "rb") as f:
        r = requests.post(upload_url, headers={"Authorization": f"OAuth {token}", "offset": "0",
                                               "file_size": str(file_size)}, data=f.read())
    _check(r, "upload")
    print("upload response:", r.text)
    # 3. Finish -> publish now, or hand Facebook the publish time.
    data = {"upload_phase": "finish", "video_id": video_id, "description": description, "access_token": token,
            "video_state": "SCHEDULED" if at else "PUBLISHED"}
    if at:
        data["scheduled_publish_time"] = schedule_time.unix(at)
    res = _check(requests.post(f"{GRAPH}/{page_id}/video_reels", data=data), "finish")
    print(("SCHEDULED for " + schedule_time.describe(at) + ":") if at else "published:", res, f"(video_id {video_id})")


def post_link(page_id, token, url, message, at=None):
    data = {"message": message, "link": url, "access_token": token}
    if at:
        data.update({"published": "false", "scheduled_publish_time": schedule_time.unix(at)})
    res = _check(requests.post(f"{GRAPH}/{page_id}/feed", data=data), "link post")
    print(("SCHEDULED for " + schedule_time.describe(at) + ":") if at else "published:", res)


def post_photo(page_id, token, image, caption, at=None):
    """Photo post (image + caption with links). Used to announce a YouTube video that is still private until its
    release time: a link post would show a 'video unavailable' preview, a photo of the thumbnail always works."""
    data = {"caption": caption, "access_token": token}
    if at:
        data.update({"published": "false", "scheduled_publish_time": schedule_time.unix(at)})
    with open(image, "rb") as f:
        res = _check(requests.post(f"{GRAPH}/{page_id}/photos", data=data, files={"source": f}), "photo post")
    print(("SCHEDULED for " + schedule_time.describe(at) + ":") if at else "published:", res)
    return res


def list_scheduled(page_id, token):
    res = _check(requests.get(f"{GRAPH}/{page_id}/scheduled_posts",
                              params={"fields": "message,scheduled_publish_time,created_time", "access_token": token}),
                 "list")
    items = res.get("data", [])
    print(f"{len(items)} scheduled post(s) on the Page")
    for it in items:
        print(" ", it.get("scheduled_publish_time"), "|", (it.get("message") or "").replace("\n", " ")[:90], "|", it["id"])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("video", nargs="?")
    ap.add_argument("text", nargs="?", default="")
    ap.add_argument("--link", help="post this URL (with the text) instead of a video")
    ap.add_argument("--photo", help="post this image with the text as caption (announcing a not-yet-public video)")
    ap.add_argument("--at", help="schedule: ISO time with offset, e.g. 2026-10-15T18:00+03:00 (10 min to ~30 days ahead)")
    ap.add_argument("--list-scheduled", action="store_true")
    a = ap.parse_args()
    secrets = load_secrets()["meta"]
    token, page_id = secrets["page_access_token"], secrets["page_id"]
    if a.list_scheduled:
        return list_scheduled(page_id, token)
    at = schedule_time.parse(a.at, MAX_AHEAD_DAYS) if a.at else None
    if a.link or a.photo:
        text = a.video if a.video and not a.text else a.text  # "--link URL 'message'" puts the message in the 1st slot
        if a.photo:
            return post_photo(page_id, token, a.photo, text, at)
        return post_link(page_id, token, a.link, text, at)
    if not a.video:
        ap.error("a video file (or --link / --list-scheduled) is required")
    post_reel(page_id, token, a.video, a.text, at)


if __name__ == "__main__":
    main()
