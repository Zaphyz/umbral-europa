# Working rules for Claude in this repository

**Start here:** read `docs/status.md` for where the work stands and what is pending. Update it whenever the state changes.

## Purpose

Automated social-media posting for the fundraiser **supporting Ukraine's defenders**. The owner (Carlos Zapata Carratalá)
drops a few files in a Google Drive folder. An automated process prepares and publishes them with minimal input.
This replaces the old, much larger local setup (2026-09 to 2026-10) on the owner's Windows PC, which used browser automation, story cards, Community
posts and a hand-scheduled backlog. The new pipeline is **deliberately simple**. Don't rebuild the old browser-driven steps unless
asked. The exact posting design is still being decided (see `docs/status.md`): don't build it ahead of the owner's decisions.

- Drop folder (Google Drive): https://drive.google.com/drive/folders/1kwGXAPYvdzLkhzU8WY56fXPlpm4syPlr
- Footage for the Kharkiv documentary belongs to the separate repo `Zaphyz/kharkiv-documentary`, not here.

## Accounts (by spoken language)

| | English | Spanish |
|---|---|---|
| YouTube | @ZapataCarratala (`UCkO2AJrRnRtWyaUi8yWrXew`) | @UmbralEuropa "El Umbral de Europa" (`UC819e9FOiHdGZ8CagYR-Wbw`) |
| Instagram | @zapatacarratala (carries both languages; IG user id `17841415275041814`) | same |
| Facebook | Page "Umbral de Europa" (Graph API page id `1353306887862876`; the id `61595044254934` in the Page URL does NOT work in the API) | same Page |
| Bluesky | zapatacarratala.bsky.social (`bluesky_en`) | umbraleuropa.bsky.social (`bluesky_es`) |

**Never post to the Wolfram Institute YouTube channels** (the same Google login can see them). `post_youtube.py` checks the
token's channel handle before every upload and aborts on a mismatch. Keep that check.

Language routing lives in `pipeline/language_routing.json` + `pipeline/youtube_channels.json`. The language comes from the speech
(faster-whisper), falling back to caption text. If it can't be told, **refuse rather than guess**.

## Standing rules from the owner

1. **Fundraiser link first in every description and caption.** EN `https://4fund.com/rr7a3j` ("Support Ukraine by donating here:"),
   ES `https://4fund.com/es/rr7a3j` ("Apoya a Ucrania donando aquí:"), followed by the one-line pitch, the in-language accounts, the post's
   own text and hashtags. Built by `pipeline/campaign.py` from `campaign.json`. New videos also get a small burned-in "Donate: …" / "Dona: …" line.
2. **Place names in Ukrainian/English forms in every language:** Kyiv, Kharkiv, Bakhmut, Luhansk, Zaporizhzhia, Dnipro, Lviv, Donbas,
   Mariupol. Never Kiev / Járkov / Kharkov / Bajmut / Dniéper. This applies to titles, bodies, hashtags, subtitles and overlays (`campaign.SPANISH_SPELLING`).
3. **Simple texts:** campaign link → brief description → links to the other accounts → hashtags. Fixed tag #StandWithUkraine (EN) /
   #UnidosPorUcrania (ES) plus 2–5 content tags. YouTube category News & Politics (25).
4. **Subtitles on by default:** `yt:cc=on` tag + `defaultAudioLanguage` = the real spoken language. SRT cues max 2 lines / ~42 chars.
5. **No flashback/date framing.** Older clips simply appear. Overlays must match the clip's content.
6. **Interview/to-camera cuts** start at the welcoming words (after set-up chatter) and end right after the closing statement.
7. **OPSEC:** blur the donated truck's licence plate and civilians in shelters. When unsure whether something reveals units or locations, ask.
   Third-party footage (forwarded news/Telegram clips) carries a rights flag. Mention it, and credit "Video: shared on social media".
8. **Publishing:** the owner's "post it" is the go-ahead for that item. Always verify the target account first and report exactly what went
   where (platform, account, id/URL, visibility). Create YouTube uploads **private**, add captions, then flip to public.
9. **Deleting:** never delete online content. Make it private / move it to drafts and tell the owner. Own local scratch files may be deleted freely.
10. Instagram captions: write other platforms' handles **without "@"** (Instagram would link them to Instagram profiles).

## Platform facts that shaped the code (re-verify if something fails)

- All four platforms accept direct file upload (resumable/binary). No public hosting is needed.
- Meta: one app "Umbral de Europa" (id `4026358547666380`). Posting uses the **Page access token** (from a System User; doesn't expire). It works for both
  IG and FB Reels. Meta's real scheduling limit is 29×24 h ahead. Meta sometimes blocks video uploads (errors 1390008 / 368) for a while.
- YouTube: a Short = vertical/square and ≤ 3 min. There is no Shorts API. Quota is 10,000 units/day (upload 1,600, captions 400).
  The OAuth app is in **Testing**, so refresh tokens die after 7 days. Publishing it needs a public homepage + privacy-policy URL (drafts in `site/`).
- Bluesky: app passwords, `atproto` SDK, 300-char posts with real link/tag facets. Posts can't be edited.
- Phone clips often carry a 90° display-matrix flag. ffmpeg autorotates it before filters, so never add a manual transpose.

## Credentials

Never commit or print them (`.gitignore` covers them). `pipeline/secrets_loader.py` reads `UMBRAL_SECRETS_JSON` (the whole secrets.json
as one env var, for cloud environments) or files in `UMBRAL_SECRETS_DIR`. Template: `pipeline/secrets.example.json`. When checking secrets,
print only masked structure (lengths/booleans).

## Git

Default branch `main`. Commit and push after each meaningful change. Don't put model identifiers in commits or files.
