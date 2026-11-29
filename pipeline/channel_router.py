"""
Decides which YouTube channel a video belongs to, so nobody has to say:
  English-speaking video -> @ZapataCarratala   (language "en")
  Spanish-speaking video -> @UmbralEuropa      (language "es")
(the mapping itself lives in youtube_channels.json).

Decision order:
  1. explicit override (--lang en|es, or --channel en|es)         -> used as given
  2. spoken language, detected locally with faster-whisper "small" on a few
     30 s windows of the audio (only counts if clearly speech and clearly en/es)
  3. language of the title + description text (stopword score; en/es only)
  4. otherwise: NO decision -> the upload is refused (never guess a channel)

If the audio and the text are both clear but disagree, the audio wins (the rule
is about the spoken language) and a warning is printed.
"""
import json
import re
import subprocess
from dataclasses import dataclass, field
from pathlib import Path

HERE = Path(__file__).parent
CHANNELS_FILE = HERE / "youtube_channels.json"
from secrets_loader import FFMPEG, FFPROBE  # noqa: E402,F401

SUPPORTED = ("en", "es")
WINDOW_S = 30
MIN_SPEECH_S = 3.0      # a window with less speech than this casts no vote
MIN_LANG_PROB = 0.60    # per-window Whisper language probability needed to cast a vote
SPANISH_LIKE = ("es", "ca", "gl")

EN_WORDS = set("""the and of to in is it you that this with for on are was we i my from at by have has had be but they
all not what how our your their there here about just so if or as an will would can could been were he she his her
good morning evening night today new day thanks thank hello people""".split())
ES_WORDS = set("""el la los las de del que y en un una unos unas es son por con para se no lo al mi su sus como más mas
pero muy nos hay esta este estos estas esto ese eso aquí aqui allí yo tú tu él ella ellos ya sin sobre entre cuando donde
dónde porque también tambien todo todos hoy ayer buenos buenas dias días noches tarde gente gracias hola desde""".split())


@dataclass
class Decision:
    lang: str | None
    source: str                       # override | audio | text | none
    detail: str = ""
    warnings: list = field(default_factory=list)

    def describe(self):
        return f"{self.lang or 'UNDECIDED'} (from {self.source}: {self.detail})" + "".join(f"\n  WARNING: {w}" for w in self.warnings)


def platform_target(lang, platform):
    """('account', key) | ('share_youtube', where) | ('skip', reason) for this language on this platform (language_routing.json)."""
    rule = json.loads((HERE / "language_routing.json").read_text(encoding="utf-8"))["routing"][lang][platform]
    for kind in ("account", "share_youtube", "skip"):
        if kind in rule:
            return kind, rule[kind]
    raise ValueError(f"language_routing.json: bad rule for {lang}/{platform}: {rule}")


def load_channels():
    return json.loads(CHANNELS_FILE.read_text(encoding="utf-8"))["channels"]


def detect_text_language(text):
    """('en'|'es'|None, detail). Dependency-free stopword/character scoring; only meant to tell en from es."""
    text = (text or "").lower()
    words = re.findall(r"[a-záéíóúüñ]+", text)
    en = sum(w in EN_WORDS for w in words)
    es = sum(w in ES_WORDS for w in words)
    es += 3 * len(re.findall(r"[¿¡ñ]", text)) + min(3, len(re.findall(r"[áéíóúü]", text)))
    detail = f"en-score {en}, es-score {es}"
    if en == es:
        return None, detail + ", inconclusive"
    if abs(en - es) < 1.5 and max(en, es) < 2:
        return None, detail + ", too little text"
    return ("en" if en > es else "es"), detail


def _duration(video):
    out = subprocess.run([FFPROBE, "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(video)],
                         capture_output=True, text=True, check=True).stdout.strip()
    return float(out)


def _audio_window(video, start, length):
    import numpy as np
    raw = subprocess.run([FFMPEG, "-v", "error", "-ss", f"{start:.2f}", "-t", f"{length}", "-i", str(video),
                          "-vn", "-ac", "1", "-ar", "16000", "-f", "f32le", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, dtype=np.float32)


def detect_audio_language(video):
    """('en'|'es'|None, detail). Votes across 1-3 windows; None unless a clear en/es majority of speech windows."""
    from faster_whisper import WhisperModel
    dur = _duration(video)
    if dur <= 75:
        windows = [(0.0, min(dur, 75))]
    else:
        windows = [(dur * f, WINDOW_S) for f in (0.10, 0.45, 0.80)]
    model = WhisperModel("small", device="cpu", compute_type="int8")
    votes = []
    notes = []
    for start, length in windows:
        audio = _audio_window(video, start, length)
        if audio.size < 16000:
            notes.append(f"@{start:.0f}s empty")
            continue
        _, info = model.transcribe(audio, language=None, vad_filter=True, beam_size=1)
        speech = getattr(info, "duration_after_vad", info.duration)
        # Whisper "small" often splits Spanish speech between es / ca / gl, so those count together as Spanish
        groups = {}
        for code, p in info.all_language_probs:
            g = SPANISH_LIKE if code in SPANISH_LIKE else code
            groups["es" if g is SPANISH_LIKE else g] = groups.get("es" if g is SPANISH_LIKE else g, 0) + p
        lang, prob = max(groups.items(), key=lambda kv: kv[1])
        if speech < MIN_SPEECH_S or prob < MIN_LANG_PROB:
            notes.append(f"@{start:.0f}s no clear speech ({speech:.1f}s speech, {lang} {prob:.2f})")
            continue
        votes.append(lang)
        notes.append(f"@{start:.0f}s {lang} {prob:.2f}")
    detail = "; ".join(notes) or "no windows"
    if not votes:
        return None, detail + " -> no usable speech"
    top = max(set(votes), key=votes.count)
    share = votes.count(top) / len(votes)
    if top not in SUPPORTED:
        return None, detail + f" -> speech is '{top}', not en/es"
    if share < 0.67:
        return None, detail + " -> windows disagree"
    return top, detail


def decide(video, title="", description="", lang=None, channel=None):
    if channel or lang:
        chosen = channel or lang
        if chosen not in SUPPORTED:
            raise SystemExit(f"--lang/--channel must be one of {SUPPORTED}, got {chosen!r}")
        return Decision(chosen, "override", "set on the command line")

    audio_lang, audio_detail = detect_audio_language(video)
    text_lang, text_detail = detect_text_language(f"{title}\n{description}")
    warnings = []
    if audio_lang:
        if text_lang and text_lang != audio_lang:
            warnings.append(f"title/description look {text_lang} but the speech is {audio_lang}; going by the speech")
        return Decision(audio_lang, "audio", audio_detail, warnings)
    if text_lang:
        return Decision(text_lang, "text", f"{text_detail} (audio: {audio_detail})")
    return Decision(None, "none", f"audio: {audio_detail}; text: {text_detail}")
