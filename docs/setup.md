# One-time setup (owner)

Decided 2026-11-29: repo public, Facebook = the Page only, Drive access by a Google service account, privacy-policy contact
c.zapata.carratala@gmail.com. Do the steps in this order: each one needs the one before.

Local credential folder (outside any repo): `E:\Windows user data\Desktop\VibeDev\UmbralEuropa\pipeline\daily_post\`.
Google Cloud project: `calm-analogy-510018-r8` (owns the existing YouTube OAuth client).

## 1. Windows: remove the old scheduled task

PowerShell: `Unregister-ScheduledTask -TaskName "UmbralEuropa quota run" -Confirm:$false`

## 2. GitHub: make the repo public and publish the site

1. github.com/Zaphyz/umbral-europa → **Settings → General → Danger Zone → Change visibility → Make public**. (History was checked
   for secrets on 2026-11-29: none.)
2. **Settings → Pages → Build and deployment → Source: GitHub Actions.**
3. **Actions → Publish site → Run workflow** (branch main). When it's green, open https://zaphyz.github.io/umbral-europa/ and
   https://zaphyz.github.io/umbral-europa/privacy.html.

## 3. Google Cloud: publish the OAuth app (ends the 7-day token expiry)

console.cloud.google.com, project `calm-analogy-510018-r8` → **Google Auth Platform** (formerly "OAuth consent screen"):
1. **Branding:** app name "Umbral de Europa", support email c.zapata.carratala@gmail.com. App home page
   `https://zaphyz.github.io/umbral-europa/`, privacy policy `https://zaphyz.github.io/umbral-europa/privacy.html`. Authorized domain
   `zaphyz.github.io`. Developer contact c.zapata.carratala@gmail.com. Save.
2. **Audience → Publish app → Confirm** (status becomes "In production"). If it offers verification, skip it: an unverified app
   works for your own account (up to 100 users) and shows a warning at sign-in.

## 4. Re-authorize both YouTube channels (on this PC, after step 3)

```
cd "E:\Windows user data\Desktop\VibeDev\UmbralEuropa\pipeline\daily_post"
& "C:\Users\czapa\AppData\Local\Programs\Python\Python312\python.exe" post_youtube.py --authorize all
```
For each of the two browser sign-ins: choose your Google account, then the channel. English first is **Zapata Carratala**, Spanish
is **El Umbral de Europa**. Never pick a Wolfram Institute channel. At "Google hasn't verified this app" click **Advanced → Go to
… (unsafe)** and allow. The script checks each channel's handle and refuses a wrong one.

## 5. Google Cloud: service account for the Drive folder

Same project:
1. **APIs & Services → Library → Google Drive API → Enable.**
2. **IAM & Admin → Service accounts → Create service account.** Name `umbral-drive`, no roles, Done. Its email is
   `umbral-drive@calm-analogy-510018-r8.iam.gserviceaccount.com`.
3. Open it → **Keys → Add key → Create new key → JSON**. Move the downloaded file into the credential folder:
   `Move-Item "$env:USERPROFILE\Downloads\calm-analogy-510018-r8-*.json" "E:\Windows user data\Desktop\VibeDev\UmbralEuropa\pipeline\daily_post\service_account.json"`
   (If key creation is blocked by a policy, stop and say so; there is a keyless alternative.)
4. Google Drive → the drop folder → **Share**: add that service-account email as **Editor** (so it can move processed files),
   untick "Notify". Then set **General access → Restricted**, so the folder isn't open to anyone with the link. If the folder is in a
   *shared drive*, add the email as a member with **Content manager** instead.

## 6. GitHub: add the secrets

github.com/Zaphyz/umbral-europa → **Settings → Secrets and variables → Actions**.

**Secrets tab → New repository secret**, one per row. Copy each file with the PowerShell line, then paste it as the value:

| Name | Copy command (run in the credential folder) |
|---|---|
| `UMBRAL_SECRETS_JSON` | `Get-Content -Raw secrets.json \| Set-Clipboard` |
| `YOUTUBE_CLIENT_SECRET_JSON` | `Get-Content -Raw client_secret.json \| Set-Clipboard` |
| `YOUTUBE_TOKEN_EN_JSON` | `Get-Content -Raw youtube_token_en.json \| Set-Clipboard` |
| `YOUTUBE_TOKEN_ES_JSON` | `Get-Content -Raw youtube_token_es.json \| Set-Clipboard` |
| `GDRIVE_SERVICE_ACCOUNT_JSON` | `Get-Content -Raw service_account.json \| Set-Clipboard` |

The YouTube tokens must be the new ones from step 4. Afterwards clear the clipboard: `Set-Clipboard -Value " "`.

**Variables tab → New repository variable:** `DRIVE_FOLDER_ID` = the part of the Drive folder link after `/folders/`, without `?usp=sharing`.

Also check **Settings → Actions → General → Fork pull request workflows**: keep "Require approval" on, so strangers' pull requests
can't run workflows.

## 7. GitHub: give Claude cloud sessions access

github.com/settings/installations → **Claude → Configure → Repository access**: include `umbral-europa` and `kharkiv-documentary`.

## 8. GitHub Desktop

- **kharkiv-documentary** (your clone in `Institute\GitRepository`): Current repository → kharkiv-documentary, branch
  `claude/kharkiv-documentary-scope-xyucni` → **Fetch origin → Pull origin**.
- **umbral-europa** (optional): **File → Add local repository →** `E:\Windows user data\Desktop\VibeDev\UmbralEuropa\umbral-europa` →
  Fetch/Pull. Secret files are ignored by `.gitignore`, so they never show up as changes.

## Then

Tell Claude it's done. A local session checks that the site is live, both YouTube tokens refresh on the right channels, and the
service account can list the folder.
