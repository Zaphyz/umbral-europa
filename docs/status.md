# Status

Last updated: 2026-11-30.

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
- YouTube EN + ES: re-authorized 2026-11-30 with the app in production; both refresh.
- Google Drive access: service account, working (2026-11-30).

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

## One-time setup: done (2026-11-30)
- Repo public. GitHub Pages serves `site/` at https://zaphyz.github.io/umbral-europa/ (and `privacy.html`).
- Google OAuth app "Umbral de Europa Daily Post" (project `calm-analogy-510018-r8`) is **In production**, unverified. Branding has the
  home page, privacy policy and authorized domain `zaphyz.github.io`.
- YouTube re-authorized: EN @ZapataCarratala (c.zapata.carratala@gmail.com), ES @UmbralEuropa (umbral.europa@gmail.com). Both tokens
  refresh. Confirmed 2026-12-13 (13 days after re-authorizing): both still refresh, so they no longer expire after 7 days.
- Drive: API enabled. Service account `umbral-drive@calm-analogy-510018-r8.iam.gserviceaccount.com` is Editor on the drop folder
  "UmbralFiles" (My Drive → Ukraine War), tested reading and writing. The folder's general access went from "anyone with the link can
  edit" to **Restricted**.
- Actions: secret `UMBRAL_CREDENTIALS` (bundle, see `CLAUDE.md`) and variable `DRIVE_FOLDER_ID`.
- Claude GitHub app: installed on all of the owner's repositories. The owner accepted its read-only Dependabot-alerts permission on 2026-11-30.

## Still open
- **Timing and review:** decided later (post immediately vs on a schedule; approval step or not). The posting workflow isn't built until then.
