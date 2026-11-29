"""
Uploads a video to YouTube (auto-classified as a Short when it's vertical/square
and under 3 minutes — there's no separate "Shorts" API).

TWO CHANNELS, CHOSEN AUTOMATICALLY (see youtube_channels.json / channel_router.py):
  English-speaking video -> @ZapataCarratala
  Spanish-speaking video -> @UmbralEuropa
Each channel has its own cached OAuth token. Before every upload the script asks
YouTube which channel the token belongs to and refuses to upload if it is not the
channel the language rule picked.

One-time setup:
  - Google Cloud project with the YouTube Data API v3 enabled, OAuth client of
    type "Desktop app" saved as client_secret.json (shared by both channels).
  - Every Google account that owns one of the channels must be a test user on the
    OAuth consent screen while it is in Testing mode.
  - Authorize each channel once, in the browser that has THAT channel's login:
        python post_youtube.py --authorize es       # or: --authorize en
    The script prints the sign-in link (and copies it to the clipboard); paste it into the right
    browser, pick the channel named in the terminal, click through the "unverified app" warning.
    Add --browser-exe "<path to that browser's .exe>" to have the link opened there automatically.
    No manager/delegate permissions are needed: the channel's own owner signs in directly.

Usage:
    python post_youtube.py <video.mp4> "<title>" "<description>" [--lang en|es] [--dry-run]

    --lang / --channel  force the language (skips detection)
    --captions x.srt    attach a subtitle track after the upload (--caption-lang, default = video language)
    --dry-run           show which channel it WOULD upload to, upload nothing

After every upload, run announce_youtube.py (standing rule: Facebook / Instagram Story / Bluesky "new video" posts).
"""
import argparse
import io
import sys

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", line_buffering=True)

import subprocess  # noqa: E402
import webbrowser  # noqa: E402
from pathlib import Path  # noqa: E402
from secrets_loader import load_secrets, HERE, SECRETS_DIR  # noqa: E402,F401
import channel_router  # noqa: E402
import campaign  # noqa: E402
import schedule_time  # noqa: E402

# upload = post the video; readonly = only used to ask "which channel is this token?"
SCOPES = ["https://www.googleapis.com/auth/youtube.upload", "https://www.googleapis.com/auth/youtube.readonly",
          "https://www.googleapis.com/auth/youtube.force-ssl"]  # force-ssl = edit metadata of published videos (update_youtube.py)
CATEGORY_NEWS_POLITICS = "25"


class _AuthLinkOpener(webbrowser.BaseBrowser):
    """Instead of opening the system default browser (which is probably signed in as the WRONG Google account for
    the channel being authorised), print the consent link, copy it to the clipboard, and - if --browser-exe was
    given - open it in exactly that browser. The sign-in comes back to http://localhost:<port> on this machine, so
    any browser (Chrome, Edge, Firefox, another profile) can be used for the click-through."""
    exe = None

    def open(self, url, new=0, autoraise=True):
        print("\n>>> AUTHORIZATION LINK - open it in the browser where the right Google account is signed in:\n"
              + url + "\n", flush=True)
        try:
            subprocess.run(["clip"], input=url.encode("ascii"), check=True)
            print("(link copied to the clipboard - paste it into the address bar of that browser)", flush=True)
        except Exception:
            pass
        if self.exe:
            subprocess.Popen([self.exe, url])
        return True


def _paths(lang):
    cfg = channel_router.load_channels()[lang]
    client_secret = str(SECRETS_DIR / load_secrets()["youtube"]["client_secret_file"])
    return cfg, client_secret, str(SECRETS_DIR / cfg["token_file"])


def _channel_of(youtube):
    items = youtube.channels().list(part="snippet", mine=True).execute().get("items", [])
    if len(items) != 1:
        return None, None, f"token sees {len(items)} channels, expected exactly 1"
    return items[0]["id"], items[0]["snippet"].get("customUrl", ""), ""


def verified_service(lang, authorize=False, browser_exe=None):
    """YouTube client for the channel of `lang`, proven to be that channel (handle check)."""
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials
    from google_auth_oauthlib.flow import InstalledAppFlow
    from googleapiclient.discovery import build

    cfg, client_secret, token_file = _paths(lang)
    expected = cfg["handle"].lstrip("@").lower()

    creds = None
    if Path(token_file).exists() and not authorize:
        # use the scopes the token was actually granted (asking for more on refresh fails with invalid_scope);
        # a token from before 2026-10-06 can upload but not edit published videos until it is re-authorized
        creds = Credentials.from_authorized_user_file(token_file)
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            import time
            for attempt in range(5):  # flaky connections: a dropped token refresh should not sink a batch
                try:
                    creds.refresh(Request())
                    break
                except Exception as e:
                    if attempt == 4 or "invalid_grant" in str(e):
                        raise
                    print(f"token refresh failed ({e.__class__.__name__}); retrying in {5 * (attempt + 1)}s")
                    time.sleep(5 * (attempt + 1))
        else:
            print(f"\n>>> When you sign in, PICK THE CHANNEL: {cfg['handle']}  ({cfg['name']})")
            flow = InstalledAppFlow.from_client_secrets_file(client_secret, SCOPES)
            _AuthLinkOpener.exe = browser_exe
            webbrowser.register("umbral-auth", _AuthLinkOpener)
            creds = flow.run_local_server(port=0, prompt="consent select_account", browser="umbral-auth",
                                          timeout_seconds=1800,
                                          success_message="Done - you can close this tab and go back to the terminal.")
        Path(token_file).write_text(creds.to_json(), encoding="utf-8")

    youtube = build("youtube", "v3", credentials=creds)
    channel_id, handle, problem = _channel_of(youtube)
    if problem or handle.lstrip("@").lower() != expected:
        Path(token_file).unlink(missing_ok=True)  # never keep a token for the wrong channel
        raise SystemExit(f"WRONG CHANNEL for '{lang}': token belongs to {handle or '?'} ({problem or channel_id}), "
                         f"expected {cfg['handle']}. Token discarded - run: python post_youtube.py --authorize {lang}")
    return youtube, channel_id


def upload_captions(youtube, video_id, srt_path, lang, name=""):
    """Attach an .srt as a (published, non-draft) subtitle track. Needs the youtube.force-ssl permission."""
    from googleapiclient.http import MediaFileUpload
    body = {"snippet": {"videoId": video_id, "language": lang, "name": name, "isDraft": False}}
    media = MediaFileUpload(srt_path, mimetype="application/octet-stream", resumable=False)
    r = youtube.captions().insert(part="snippet", body=body, media_body=media).execute()
    print(f"captions added: {lang} track {r.get('id')} ({Path(srt_path).name})")
    return r


def authorize(which, browser_exe=None):
    for lang in (channel_router.SUPPORTED if which == "all" else [which]):
        _, channel_id = verified_service(lang, authorize=True, browser_exe=browser_exe)
        print(f"OK: {lang} -> {channel_router.load_channels()[lang]['handle']} (channel id {channel_id})")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("video", nargs="?")
    ap.add_argument("title", nargs="?", default="")
    ap.add_argument("description", nargs="?", default="")
    ap.add_argument("--lang", choices=channel_router.SUPPORTED)
    ap.add_argument("--channel", choices=channel_router.SUPPORTED, help="same as --lang")
    ap.add_argument("--privacy", choices=["public", "unlisted", "private"], default="public",
                    help="visibility of the upload (default public; use private for a test upload)")
    ap.add_argument("--tags", default="", help="3-5 comma-separated tags chosen for this post (the campaign tag is added automatically)")
    ap.add_argument("--no-campaign", action="store_true", help="do NOT add the standard campaign/accounts text to the description")
    ap.add_argument("--audio-lang", help="language actually SPOKEN in the video when it differs from the channel/metadata "
                                         "language (e.g. an English conversation uploaded to the Spanish channel with Spanish subtitles)")
    ap.add_argument("--captions", help="an .srt to attach as a subtitle track right after the upload")
    ap.add_argument("--caption-lang", help="language of --captions (default: the video's language)")
    ap.add_argument("--thumbnail", help="custom thumbnail image (JPG/PNG, max 2 MB; the channel must be verified for custom thumbnails)")
    ap.add_argument("--publish-at", help="schedule instead of publishing now: the video stays private and YouTube itself makes it "
                                         "public at this time (ISO with offset, e.g. 2026-10-15T18:00+03:00) - no machine needed then")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--authorize", choices=[*channel_router.SUPPORTED, "all"], help="one-time sign-in for a channel")
    ap.add_argument("--browser-exe", help="with --authorize: open the sign-in link in this browser executable "
                                          "(e.g. the one that has the Umbral Europa login); default: just print/copy the link")
    args = ap.parse_args()

    if args.authorize:
        return authorize(args.authorize, args.browser_exe)
    if not args.video:
        ap.error("video is required (or use --authorize)")
    publish_at = schedule_time.parse(args.publish_at) if args.publish_at else None
    if publish_at:
        print("scheduled release:", schedule_time.describe(publish_at))

    decision = channel_router.decide(args.video, args.title, args.description, args.lang, args.channel)
    print("YouTube routing:", decision.describe())
    if not decision.lang:
        raise SystemExit("Could not tell whether this is English or Spanish - nothing uploaded. "
                         "Re-run with --lang en or --lang es.")
    cfg = channel_router.load_channels()[decision.lang]
    print(f"-> channel {cfg['handle']} ({cfg['name']})")
    if args.dry_run:
        tags = [t for t in args.tags.split(",") if t.strip()]
        print("description would be:\n" + (args.description if args.no_campaign
                                             else campaign.youtube_description(decision.lang, args.description, tags)))
        print("tags:", campaign.youtube_tags(decision.lang, tags), "| category: News & Politics")
        if publish_at:
            print("would be scheduled to go public:", schedule_time.describe(publish_at))
        print("dry run: nothing uploaded")
        return

    youtube, channel_id = verified_service(decision.lang)
    print(f"token verified: uploading as {cfg['handle']} ({channel_id})")

    from googleapiclient.http import MediaFileUpload

    tags = [t for t in args.tags.split(",") if t.strip()]
    if not tags:
        print("WARNING: no --tags given; only the campaign tag will be set")
    description = args.description if args.no_campaign else campaign.youtube_description(decision.lang, args.description, tags)
    snippet = {
        "title": args.title,
        "description": description,
        "tags": campaign.youtube_tags(decision.lang, tags),
        "categoryId": CATEGORY_NEWS_POLITICS,
        "defaultLanguage": decision.lang,
    }
    if args.audio_lang:
        snippet["defaultAudioLanguage"] = args.audio_lang
    elif decision.source in ("audio", "override"):
        snippet["defaultAudioLanguage"] = decision.lang
    # Always created PRIVATE and switched to the requested privacy only at the very end: YouTube creates the video
    # entry as soon as the upload starts, so an interrupted upload would otherwise leave a broken PUBLIC video
    # (happened 2026-10-07). Subtitles/thumbnail are also in place before anyone can see it.
    body = {
        "snippet": snippet,
        "status": {
            "privacyStatus": "private",
            "selfDeclaredMadeForKids": False,
        },
    }
    # 32 MB chunks + retries: a dropped connection on a multi-GB upload resumes instead of starting over
    media = MediaFileUpload(args.video, chunksize=32 * 1024 * 1024, resumable=True, mimetype="video/mp4")
    request = youtube.videos().insert(part="snippet,status", body=body, media_body=media)

    import time
    from googleapiclient.errors import HttpError
    response, failures = None, 0
    while response is None:
        try:
            status, response = request.next_chunk(num_retries=8)
            failures = 0
            if status:
                print(f"uploaded {int(status.progress() * 100)}%", flush=True)
        except HttpError as e:  # 4xx = a real problem (quota, auth); 5xx is already retried by num_retries
            raise
        except Exception as e:  # dropped connection / SSL EOF on a flaky line: resume the same upload session
            failures += 1
            if failures > 30:
                raise
            wait = min(60, 5 * failures)
            print(f"upload interrupted ({e.__class__.__name__}); resuming in {wait}s (attempt {failures})", flush=True)
            time.sleep(wait)
    print("uploaded (private for now):", response.get("id"), f"| channel {response['snippet'].get('channelId')}")
    if args.captions:
        try:
            upload_captions(youtube, response["id"], args.captions, args.caption_lang or decision.lang)
        except Exception as e:  # the video is up; don't fail the run over the subtitle track
            print(f"CAPTIONS FAILED (video is published, add the .srt in Studio or re-run): {e}")
    if args.thumbnail:
        try:
            from googleapiclient.http import MediaFileUpload as _M
            youtube.thumbnails().set(videoId=response["id"], media_body=_M(args.thumbnail)).execute()
            print("thumbnail set:", args.thumbnail)
        except Exception as e:
            print(f"THUMBNAIL FAILED (set it in Studio): {e}")

    if publish_at:  # YouTube itself flips it to public at publishAt (it must stay private until then)
        r = youtube.videos().update(part="status", body={"id": response["id"], "status": {
            "privacyStatus": "private", "publishAt": schedule_time.rfc3339(publish_at), "selfDeclaredMadeForKids": False}}).execute()
        print("SCHEDULED:", response["id"], f"https://youtube.com/watch?v={response['id']}",
              f"| goes public {schedule_time.describe(publish_at)} | publishAt confirmed: {r['status'].get('publishAt')}")
        return
    privacy = "private"
    if args.privacy != "private":
        r = youtube.videos().update(part="status", body={"id": response["id"], "status": {
            "privacyStatus": args.privacy, "selfDeclaredMadeForKids": False}}).execute()
        privacy = r.get("status", {}).get("privacyStatus")
    print("published:", response.get("id"), f"https://youtube.com/watch?v={response.get('id')}",
          f"| channel {response['snippet'].get('channelId')} | privacy {privacy}")
    if privacy != args.privacy:
        print(f"NOTE: asked for {args.privacy} but YouTube set this video to {privacy} - unaudited API projects can be "
              "forced to private; check YouTube Studio / the API compliance audit.")


if __name__ == "__main__":
    main()
