# Status

Last updated: 2026-11-29.

## Done
- Repo created and seeded from the old local pipeline (`E:\Windows user data\Desktop\VibeDev\UmbralEuropa\pipeline\daily_post`, last used
  2026-10-11). Only the core posting code came over. Backlog-specific tools (quota runner, Studio/Business Suite helpers, story cards,
  Community-post texts) stay on the owner's PC.
- Code made portable: ffmpeg/ffprobe from PATH or `FFMPEG_PATH`/`FFPROBE_PATH`, the font from `UMBRAL_FONT` or OS defaults, and credentials from
  `UMBRAL_SECRETS_JSON` or `UMBRAL_SECRETS_DIR`. `prepare_video.py` was smoke-tested on Windows (1080×1920 output OK).
- Standing rules and platform facts written into `CLAUDE.md`.
- Draft homepage + privacy policy in `site/` (for publishing the Google OAuth app).

## Credential state (checked 2026-11-29 from the owner's PC)
- Meta Page token: works (Page "Umbral de Europa"; IG @zapatacarratala).
- Bluesky app passwords EN + ES: work.
- YouTube EN + ES: **refresh tokens expired** (`invalid_grant`, Testing-mode app). They need re-authorizing, and publishing the OAuth app for unattended use.
- Google Drive access for the drop folder: service account being set up (`docs/setup.md` step 5).

## History
- The old setup's last scheduled content went out on 2026-11-09 (14 long videos × 2 languages, 16 dailies, Oct 11 – Nov 9). Nothing has been
  queued since.

## Decisions (owner, 2026-11-29)
- **Inputs: any kind of file**, dropped in the Drive folder. Mostly vertical phone clips, but also photos in any orientation, longer videos,
  and footage from a 4K stabilized camera. The pipeline must handle every case: vertical → Reel/Short, horizontal or long → regular YouTube video,
  photos → image posts. 4K camera files are large (often HEVC/10-bit), so transcode them before upload.
- **Platforms:** YouTube, Instagram, Facebook, Bluesky. Facebook means the **Page** "Umbral de Europa", because the API can't post to a personal profile.
- **Runner: hybrid.** GitHub Actions does the mechanical steps (pick up new files, transcode, upload, post). Claude does editing and
  contextual information (what a clip shows, captions, titles).
- **The repo is public** (2026-11-29), so GitHub Pages can serve `site/`. Rule 11 in `CLAUDE.md` keeps operational data out of it.
- **Facebook: the Page only** (2026-11-29). No personal-profile sharing. `language_routing.json` still has the old
  `share_youtube` → personal-profile entry; replace it with a Page post when the posting flow is built.
- **Drive access: Google service account** (2026-11-29). The folder is shared with it and has no link sharing. Folder id = Actions variable
  `DRIVE_FOLDER_ID`.
- **Privacy-policy contact:** c.zapata.carratala@gmail.com (filled in `site/privacy.html`).
- **Windows task** "UmbralEuropa quota run": the owner deletes it.

## In progress: one-time setup by the owner
Checklist in `docs/setup.md`: make public, Pages, publish the OAuth app, re-authorize YouTube, service account + Drive share, Actions
secrets, Claude app access. `.github/workflows/pages.yml` publishes `site/`. After the owner reports it done, a local session verifies the site,
both YouTube tokens and Drive listing.

## Still open
- **Timing and review:** decided later (post immediately vs on a schedule; approval step or not). The posting workflow isn't built until then.
