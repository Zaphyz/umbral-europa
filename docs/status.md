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
- Google Drive access for the drop folder: not set up yet.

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
- **The repo may be made public if needed** (for GitHub Pages hosting of `site/`).

## Still open
- **Timing and review:** decided later (post immediately vs on a schedule; approval step or not).
- **Drive access method:** a Google service account with the folder shared to it (recommended: no expiring token), or OAuth.
- **Public repo vs separate site repo:** recommended is to keep this repo private and publish only `site/` from a small public repo. Posting logs and
  Claude's contextual notes (places, times) could otherwise be public before or after posting, which is an OPSEC risk.
- **Contact email** for the privacy policy (`site/privacy.html`).
