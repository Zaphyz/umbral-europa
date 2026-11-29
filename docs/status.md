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

## Waiting on the owner
- **How posting should operate:** what kinds of files get dropped, which platforms each goes to, captions (written by the owner, by Claude,
  or both), immediate vs scheduled, and review before publishing or not.
- **Where the automation runs:** a scheduled Claude cloud routine, GitHub Actions, or both. It needs the credentials stored in that environment.
- **Drive access method:** a Google service account with the folder shared to it (recommended: no expiring token), or OAuth.
- **Privacy-policy hosting:** GitHub Pages on a private repo needs a paid GitHub plan. Otherwise a small public repo or Google Sites. Also a contact email for the policy.
- **Move to the Kharkiv documentary repo:** how operations continue there.
