"""
Posts a video to Bluesky.

Setup needed once: Bluesky app -> Settings -> App Passwords -> create one,
put your handle + that app password into secrets.json under "bluesky".
No developer account, no app review, nothing else needed.

Two accounts: "en" (secrets.json -> "bluesky_en", older name "bluesky": the personal @zapatacarratala account) and
"es" (secrets.json -> "bluesky_es": the Umbral Europa account @umbraleuropa, "El Umbral de Europa"). App passwords only.

Usage:
    python post_bluesky.py <video.mp4> "<post text>" [--account en|es]
    python post_bluesky.py --link <url> "<post text>" [--card-title ..] [--card-thumb image.jpg] [--account en|es]
        (text post with a link-preview card, e.g. announcing a YouTube upload)
"""
import sys
import io

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")

from secrets_loader import load_secrets  # noqa: E402


def main():
    args = sys.argv[1:]
    account, lang = "en", None
    if "--account" in args:
        i = args.index("--account")
        account = args[i + 1]
        del args[i:i + 2]
    if "--lang" in args:  # language of the post text (Bluesky metadata used for feeds/filters)
        i = args.index("--lang")
        lang = args[i + 1]
        del args[i:i + 2]
    opts = {}
    for flag in ("--link", "--card-title", "--card-description", "--card-thumb"):
        if flag in args:
            i = args.index(flag)
            opts[flag] = args[i + 1]
            del args[i:i + 2]
    video_path, text = (None, args[0]) if "--link" in opts else (args[0], args[1])
    all_secrets = load_secrets()  # blocks: "bluesky_en" (or the older name "bluesky") and "bluesky_es"
    key = f"bluesky_{account}" if f"bluesky_{account}" in all_secrets else ("bluesky" if account == "en" else f"bluesky_{account}")
    secrets = all_secrets.get(key)
    if not secrets or not secrets.get("handle") or not secrets.get("app_password"):
        print(f"No Bluesky credentials for the '{account}' account: add a \"{key}\" block "
              f"(handle + app_password) to secrets.json.")
        sys.exit(1)
    print(f"Bluesky account: {secrets['handle']}")

    try:
        from atproto import Client
    except ImportError:
        print("Missing dependency. Run: pip install atproto")
        sys.exit(1)

    client = Client()
    client.login(secrets["handle"], secrets["app_password"])

    # URLs and #hashtags in the text become real links / tags (Bluesky needs "facets"; plain text is not enough)
    import re
    from atproto import client_utils, models
    builder = client_utils.TextBuilder()
    for part in re.split(r"(https?://\S+|(?<!\w)#\w+)", text):
        if re.match(r"https?://", part):
            builder.link(part, part)
        elif re.fullmatch(r"#\w+", part or ""):
            builder.tag(part, part[1:])
        elif part:
            builder.text(part)

    if "--link" in opts:  # text post + link-preview card (Bluesky doesn't fetch previews itself; the post carries them)
        thumb = None
        if opts.get("--card-thumb"):
            with open(opts["--card-thumb"], "rb") as f:
                thumb = client.upload_blob(f.read()).blob
        card = models.AppBskyEmbedExternal.External(uri=opts["--link"], title=opts.get("--card-title", opts["--link"]),
                                                    description=opts.get("--card-description", ""), thumb=thumb)
        post = client.send_post(text=builder, embed=models.AppBskyEmbedExternal.Main(external=card),
                                langs=[lang] if lang else None)
        print("posted:", post.uri)
        return

    with open(video_path, "rb") as f:
        video_bytes = f.read()
    print(f"uploading {len(video_bytes)} bytes to Bluesky...")
    alt = re.sub(r"https?://\S+|#\w+", "", text).strip()[:900]
    # send_video() handles: uploadVideo -> poll getJobStatus until COMPLETED -> createRecord
    post = client.send_video(
        video=video_bytes,
        video_alt=alt,
        text=builder,
        langs=[lang] if lang else None,
    )
    print("posted:", post.uri)


if __name__ == "__main__":
    main()
