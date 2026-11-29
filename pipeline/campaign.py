"""
Standard text for every post (campaign.json, approved 2026-10-06). Order on every platform:

    Support Ukraine by donating here: <campaign link>        (Spanish: "Apoya a Ucrania donando aquí: <link>")
    <one-sentence pitch>

    Follow in English: / Síguenos en español:               (links to the in-language accounts)
    YouTube: ... / Instagram: ... / Facebook: ... / Bluesky: ...

    <what this post is about>

    #StandWithUkraine #Tag2 #Tag3                           (#UnidosPorUcrania for Spanish)

Per platform: YouTube = full text + tags field; Instagram = handles instead of URLs (caption links aren't clickable) +
"link in bio"; Facebook = full text with the YouTube link; Bluesky = donate line + body + hashtags within 300 characters.
Tags: 3-6 per post, chosen from the post's content; the first is always the fixed campaign hashtag.
Ukrainian spellings everywhere, Spanish included (user 2026-10-10): Kyiv, Kharkiv - never Kiev/Járkov/Kharkov.
YouTube descriptions (user 2026-10-10): campaign link first, then a brief description, then the other links + hashtags.
"""
import json
import re
import unicodedata
from pathlib import Path

HERE = Path(__file__).parent
_DATA = json.loads((HERE / "campaign.json").read_text(encoding="utf-8"))
URL_RE = re.compile(r"https?://\S+")
SPANISH_SPELLING = {"Kiev": "Kyiv", "Járkov": "Kharkiv", "Jarkov": "Kharkiv", "Kharkov": "Kharkiv", "Bajmut": "Bakhmut",
                    "Donbás": "Donbas", "Leópolis": "Lviv", "Lugansk": "Luhansk", "Mariúpol": "Mariupol",
                    "Zaporiyia": "Zaporizhzhia", "Dniéper": "Dnipro",
                    "Igor Terejov": "Ihor Terekhov"}  # English/Ukrainian spellings, never Russian-derived


def url(lang):
    return _DATA[lang]["url"]


def header(lang):
    d = _DATA[lang]
    return f"{d['donate']} {d['url']}\n{d['pitch']}"


def accounts(lang, style="url", skip=()):
    d = _DATA[lang]
    rows = [f"{name}: {u if style == 'url' else h}" for name, u, h in d["accounts"] if name not in skip]
    block = d["follow"] + "\n" + "\n".join(rows)
    if d.get("cross"):  # English texts also point to the Spanish (Umbral de Europa) accounts, for their visibility
        block += "\n\n" + d["cross"]["label"] + " " + " · ".join(
            f"{name} {u if style == 'url' else h}" for name, u, h in d["cross"]["accounts"])
    return block


def _clean_tag(t, lang):
    t = t.strip().lstrip("#")
    for a, b in SPANISH_SPELLING.items():
        t = re.sub(rf"\b{a}\b", b, t)
    return t


def tag_list(lang, tags):
    """Fixed campaign tag + the post's own tags (deduplicated, Spanish spelling for Spanish)."""
    out, seen = [], set()
    for t in [_DATA[lang]["fixed_tag"], *(tags or [])]:
        t = _clean_tag(t, lang)
        if t and t.lower() not in seen:
            seen.add(t.lower())
            out.append(t)
    return out


def hashtag(t):
    """'war in Ukraine' -> '#WarInUkraine' (accents removed so the hashtag doesn't break)."""
    t = unicodedata.normalize("NFKD", t).encode("ascii", "ignore").decode()
    words = re.findall(r"[A-Za-z0-9]+", t)
    return "#" + "".join(w if w[:1].isupper() else w[:1].upper() + w[1:] for w in words)


def hashtags(lang, tags, n):
    return " ".join(hashtag(t) for t in tag_list(lang, tags)[:n])


def youtube_tags(lang, tags):
    """Tags field: plain words/phrases, within YouTube's 500-character budget."""
    out, total = [], 0
    for t in tag_list(lang, tags):
        if total + len(t) + 1 > 480:
            break
        out.append(t)
        total += len(t) + 1
    return out


def _body(lang, body):
    """The post's own text without any campaign block, with the Ukrainian place-name spellings (Kyiv, Kharkiv)."""
    b = strip_campaign(body)
    for a, c in SPANISH_SPELLING.items():
        b = re.sub(r"\b" + a + r"\b", c, b)
    return b


def _join(*parts):
    return "\n\n".join(p.strip() for p in parts if p and p.strip())


def youtube_description(lang, body="", tags=()):
    """Campaign link first, then the brief description, then the other links and hashtags (user, 2026-10-10)."""
    d = _DATA[lang]
    return _join(f"{d['donate']} {d['url']}", _body(lang, body), accounts(lang, "url"), hashtags(lang, tags, 3))[:5000]


def instagram_caption(lang, body="", tags=()):
    d = _DATA[lang]
    return _join(f"{header(lang)}\n{d['link_in_bio']}", strip_campaign(body), accounts(lang, "handle", skip=("Instagram",)),
                 hashtags(lang, tags, 5))[:2200]


def facebook_text(lang, body="", youtube_url="", tags=()):
    return _join(header(lang), _join(_body(lang, body), youtube_url), accounts(lang, "url", skip=("Facebook",)),
                 hashtags(lang, tags, 4))


def bluesky_text(lang, body="", tags=(), limit=300):
    """Donate line + as much of the body as fits + hashtags, within Bluesky's 300 characters."""
    d = _DATA[lang]
    head = f"{d['donate']} {d['url']}"
    tail = hashtags(lang, tags, 3)
    room = limit - len(head) - len(tail) - 4
    body = _body(lang, body)
    if room > 15 and body:
        body = body if len(body) <= room else body[: room - 1].rstrip() + "…"
        return f"{head}\n\n{body}\n\n{tail}"
    return f"{head}\n\n{tail}"[:limit]


def facebook_bilingual(es_title, es_url, en_title, en_url, tags_es=()):
    """One announcement for the (Spanish) Umbral de Europa Page covering both versions of a video."""
    d = _DATA["es"]
    body = f"{d['new_video']} {_body('es', es_title)}\n{es_url}\n\nEnglish version: {en_title}\n{en_url}"
    return _join(header("es"), body, accounts("es", "url", skip=("Facebook",)), hashtags("es", tags_es, 4))


def community_post(lang, title, url, tags=()):
    """YouTube Community post on the channel of `lang`: donation line, 'New video out: <title>' + link, hashtags."""
    d = _DATA[lang]
    return _join(f"{d['donate']} {d['url']}", f"{d['new_video']} {_body(lang, title)}\n{url}", hashtags(lang, tags, 3))


def announcement(lang, title, youtube_url):
    """'New video out: <title>' + link -- the body of the posts that announce every YouTube upload."""
    return f"{_DATA[lang]['new_video']} {_body(lang, title)}\n{youtube_url}"


def story_lines(lang):
    """(kicker, where) for the Instagram Story card: ('NEW VIDEO', 'Now on YouTube')."""
    return _DATA[lang]["story_kicker"], _DATA[lang]["story_where"]


def youtube_handle(lang):
    return next(h for name, _, h in _DATA[lang]["accounts"] if name == "YouTube")


def overlay(lang):
    """Short on-screen message burned into videos: 'Donate: 4fund.com/rr7a3j' / 'Dona: 4fund.com/es/rr7a3j'."""
    return f"{_DATA[lang]['overlay_word']}: {url(lang).replace('https://', '')}"


_OLD_PITCHES = ("Donate to my fundraiser supporting Ukraine's defenders", "Dona a mi campaña de apoyo a los defensores de Ucrania",
                "APORTA UNA DONACIÓN", "DONATE", "Apoya la defensa de Ucrania")


_OLD_FULL_PITCHES = (
    "Donate to my fundraiser supporting Ukraine's defenders. I'm personally raising funds to complete a mission delivering a truck "
    "for medical evacuations and equipment for drone detection, helping save the lives of defenders and civilians in Ukraine.",
    "Dona a mi campaña de apoyo a los defensores de Ucrania. Estoy recaudando fondos personalmente para completar una misión: "
    "entregar un camión para evacuaciones médicas y equipos de detección de drones, para ayudar a salvar la vida de defensores y "
    "civiles en Ucrania.",
)


def strip_campaign(text):
    """Remove any campaign/accounts block (old or current wording) and trailing hashtag lines -> just the post's own text."""
    lines = (text or "").strip().splitlines()
    known_starts = (tuple(_DATA[l]["donate"] for l in _DATA if l in ("en", "es")) + _OLD_PITCHES
                    + tuple(_DATA[l]["pitch"][:40] for l in ("en", "es")) + tuple(_DATA[l]["follow"] for l in ("en", "es"))
                    + ("YouTube:", "Instagram:", "Facebook:", "Bluesky:") + tuple(_DATA[l]["link_in_bio"] for l in ("en", "es")))
    while lines and (not lines[0].strip() or lines[0].strip().startswith(known_starts)
                     or re.fullmatch(r"https?://4fund\.com/\S*", lines[0].strip())):
        first = lines[0].strip()
        rest = ""
        for pitch in _OLD_FULL_PITCHES:  # Studio's bulk editor glued the old pitch and the video's first line together
            if first.startswith(pitch):
                rest = first[len(pitch):].strip()
        lines.pop(0)
        if rest:
            lines.insert(0, rest)
            break
    while lines and (not lines[-1].strip() or re.fullmatch(r"(#\w+\s*)+", lines[-1].strip())):
        lines.pop()
    return "\n".join(lines).strip()


def with_campaign(lang, body=""):
    """Backwards-compatible name: the YouTube description without tags."""
    return youtube_description(lang, body)
