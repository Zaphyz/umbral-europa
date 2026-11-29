"""
Orchestrates one daily multi-platform post end to end:
  raw clip -> prepare_video.py (rotation fix + overlay) -> decide the language once -> post to each
  platform's account for that language, continuing past any single platform's failure so one bad
  token doesn't block the others.

Language routing (language_routing.json, nobody has to say where it goes):
  English-speaking video -> YouTube @ZapataCarratala, Bluesky @zapatacarratala, Instagram @zapatacarratala
  Spanish-speaking video -> YouTube @UmbralEuropa + Bluesky @umbraleuropa + Instagram @zapatacarratala (personal IG takes both languages)
  Both languages         -> the YouTube link is then shared on the personal Facebook profile. There is no API for
                            that, so this script ends with a "FACEBOOK SHARE PENDING" line and Claude does the
                            share through the browser (Browser A, the c.zapata.carratala@gmail.com window).
The language comes from the speech (local Whisper), falling back to the caption text; if it can't be told
the whole run stops before posting anything. Add --lang en|es only to force it.

Usage:
    python run_daily.py <raw_video.mp4> "<overlay line 1>" ["<overlay line 2>"] --caption "<shared caption text>"
    python run_daily.py <raw_video.mp4> "<overlay>" --caption "<text>" --plan-only     (show the plan, post nothing)

Example:
    python run_daily.py "..\\..\\raw\\Daily\\daily_to_camera_street_apartments.mp4" "Buenos dias Kyiv" --caption "Buenos dias desde Kyiv"
"""
import argparse
import re
import subprocess
import sys
import io
from pathlib import Path

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", line_buffering=True)

HERE = Path(__file__).parent
PY = sys.executable

import channel_router  # noqa: E402
import campaign  # noqa: E402

PLATFORMS = ["instagram", "bluesky", "youtube", "facebook"]  # facebook last: it shares the YouTube link


def run(label, *args):
    """Run a script, echo its output live, return (ok, full_output)."""
    print(f"\n=== {label} ===")
    proc = subprocess.Popen([PY, *args], cwd=HERE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                            text=True, encoding="utf-8", errors="replace")
    lines = []
    for line in proc.stdout:
        print(line, end="")
        lines.append(line)
    proc.wait()
    if proc.returncode != 0:
        print(f"!!! {label} FAILED (exit {proc.returncode}) — continuing with the rest")
    return proc.returncode == 0, "".join(lines)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("raw_video")
    ap.add_argument("overlay_lines", nargs="+", help="one or more lines for the burned-in text")
    ap.add_argument("--caption", required=True, help="shared caption/description text for all platforms")
    ap.add_argument("--lang", choices=["en", "es"], help="force the language (normally detected from the speech)")
    ap.add_argument("--tags", default="", help="3-5 comma-separated tags for this post, chosen from its content "
                                               "(campaign hashtag added automatically; Spanish uses 'Kiev')")
    ap.add_argument("--skip", nargs="*", default=[], choices=PLATFORMS)
    ap.add_argument("--plan-only", action="store_true", help="decide the language and show where it would go; prepare/post nothing")
    args = ap.parse_args()

    title = args.overlay_lines[0]
    prepared = HERE / "prepared_output.mp4"

    decision = channel_router.decide(args.raw_video, title, args.caption, lang=args.lang)
    print("\nLanguage:", decision.describe())
    if not decision.lang:
        print("Could not tell whether this is English or Spanish — NOTHING was posted. Re-run with --lang en or --lang es.")
        sys.exit(2)
    lang = decision.lang

    plan = {p: channel_router.platform_target(lang, p) for p in PLATFORMS}
    print(f"\nPlan for a {lang.upper()} video:")
    for platform, (kind, val) in plan.items():
        if platform in args.skip:
            print(f"  {platform:<10} skipped by --skip")
        elif kind == "account":
            print(f"  {platform:<10} -> account '{val}'")
        elif kind == "share_youtube":
            print(f"  {platform:<10} -> share the YouTube link on the {val} (browser, after the upload)")
        else:
            print(f"  {platform:<10} not posted: {val}")

    if args.plan_only:
        print("\n(plan only — nothing prepared or posted)")
        return

    # prepare AFTER the language is known: the small donation message on screen is language-specific
    ok, _ = run("prepare_video", str(HERE / "prepare_video.py"), args.raw_video, str(prepared), *args.overlay_lines,
                "--donate", campaign.overlay(lang))
    if not ok:
        print("Video prep failed — aborting, nothing was posted.")
        sys.exit(1)

    # every text leads with the donation campaign (campaign.py); YouTube prepends it itself inside post_youtube.py
    tags = [t.strip() for t in args.tags.split(",") if t.strip()]
    cmds = {  # standard campaign + accounts text and the post's tags, formatted per platform by campaign.py
        "instagram": lambda acct: ["post_instagram.py", str(prepared), campaign.instagram_caption(lang, args.caption, tags)],
        "bluesky": lambda acct: ["post_bluesky.py", str(prepared), campaign.bluesky_text(lang, args.caption, tags),
                                 "--account", acct, "--lang", lang],
        "youtube": lambda acct: ["post_youtube.py", str(prepared), title, args.caption, "--lang", lang, "--tags", ",".join(tags)],
    }
    results, youtube_url = {}, None
    for platform in PLATFORMS:
        kind, val = plan[platform]
        if platform in args.skip:
            results[platform] = "skipped (--skip)"
        elif kind == "skip":
            results[platform] = f"not posted — {val}"
        elif kind == "account":
            script, *rest = cmds[platform](val)
            ok, out = run(f"post_{platform}", str(HERE / script), *rest)
            results[platform] = "OK" if ok else "FAILED"
            if platform == "youtube" and ok:
                m = re.search(r"https://youtube\.com/watch\?v=[\w-]+", out)
                youtube_url = m.group(0) if m else None
                if m:
                    results[platform] = f"OK — {youtube_url}"
        elif kind == "share_youtube":
            if youtube_url:
                share_text = campaign.facebook_text(lang, args.caption, youtube_url, tags)
                results[platform] = (f"FACEBOOK SHARE PENDING — Claude shares this on the {val} through the browser "
                                     f"(campaign link first, YouTube link last):\n----\n{share_text}\n----")
            else:
                results[platform] = "not shared — there is no YouTube link (upload failed or was skipped)"

    print(f"\n=== SUMMARY ({lang.upper()}) ===")
    for platform in PLATFORMS:
        print(f"  {platform}: {results[platform]}")


if __name__ == "__main__":
    main()
