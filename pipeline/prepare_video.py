"""
Prepares a raw phone/gimbal clip for multi-platform short-form posting:
  1. Bakes in any rotation metadata (phone videos often store landscape pixels
     with a 90-degree "display matrix" rotation flag; some upload pipelines/players
     ignore that flag and show the video sideways, so we physically rotate the
     pixels instead of relying on metadata).
  2. Re-encodes to a broadly compatible H.264/AAC MP4 (not HEVC), since not
     every platform's upload path is guaranteed to transcode HEVC cleanly.
  3. Burns in a sticker-style text overlay (position/size tuned for the
     safe zone above Reels/Shorts' bottom caption+UI area).

Usage:
    python prepare_video.py <input.mp4> <output.mp4> "<overlay text line 1>" ["<line 2>"] [--donate "Donate: 4fund.com/rr7a3j"]
"""
import subprocess
import sys
import io
import json

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8")

from secrets_loader import FFMPEG, FFPROBE, font_file  # noqa: E402


def get_rotation(path):
    res = subprocess.run(
        [FFPROBE, "-v", "error", "-select_streams", "v:0",
         "-show_entries", "stream_side_data=rotation", "-of", "json", path],
        capture_output=True, text=True)
    try:
        data = json.loads(res.stdout)
        sd = data["streams"][0].get("side_data_list", [])
        for d in sd:
            if "rotation" in d:
                return int(d["rotation"])
    except Exception:
        pass
    return 0


def build_filter(lines, donate=None):
    # NOTE: ffmpeg's decoder applies the display-matrix rotation automatically
    # (autorotate defaults to on in modern ffmpeg) *before* any -vf filters run,
    # so the frames arriving here are already upright. We still re-encode
    # (below, without a manual transpose) so the OUTPUT file's pixels are
    # physically upright with no rotation flag at all — this is what "baking
    # in" the rotation means in practice: not applying our own transpose, but
    # making sure autorotate's correction gets written into the encoded pixels
    # rather than staying a metadata flag that some upload pipelines might ignore.
    parts = []
    parts.append("scale=1080:1920:force_original_aspect_ratio=decrease")
    parts.append("pad=1080:1920:(ow-iw)/2:(oh-ih)/2:color=black")
    parts.append("setsar=1")

    # Sticker-style text: bold white text, black outline, semi-opaque rounded backing box,
    # placed in the upper-third safe zone (clear of the bottom caption/UI clutter on
    # Reels/Shorts/Facebook, and clear of the top profile/follow UI).
    y_start = 260
    for i, line in enumerate(lines):
        y = y_start + i * 100
        escaped = line.replace("\\", "\\\\").replace(":", "\\:").replace("'", "\\'")
        parts.append(
            f"drawtext=fontfile='{font_file()}':text='{escaped}':"
            f"fontsize=64:fontcolor=white:borderw=4:bordercolor=black@0.8:"
            f"box=1:boxcolor=black@0.35:boxborderw=20:"
            f"x=(w-text_w)/2:y={y}"
        )
    if donate:
        # small, subtle-but-visible donation message: lower-left, above the bottom caption/UI zone
        esc = donate.replace("\\", "\\\\").replace(":", "\\:").replace("'", "\\'")
        parts.append(
            f"drawtext=fontfile='{font_file()}':text='{esc}':"
            f"fontsize=38:fontcolor=white@0.92:borderw=2:bordercolor=black@0.7:"
            f"box=1:boxcolor=black@0.40:boxborderw=14:"
            f"x=48:y=h*0.72"
        )
    return ",".join(parts)


BASE = "scale=1080:1920:force_original_aspect_ratio=decrease,pad=1080:1920:(ow-iw)/2:(oh-ih)/2:color=black,setsar=1"
PHOTO_EXT = (".jpg", ".jpeg", ".png", ".webp")


def _esc(t):
    return t.replace("\\", "\\\\").replace(":", "\\:").replace("'", "’").replace(",", "\\,").replace("%", "\\%")


def text_filters(lines, donate=None, credits=()):
    """Title sticker lines (upper safe zone), donation line (lower left) and source credits for third-party B-roll."""
    out = []
    for i, line in enumerate(lines):
        out.append(f"drawtext=fontfile='{font_file()}':text='{_esc(line)}':fontsize=64:fontcolor=white:"
                   f"borderw=4:bordercolor=black@0.8:box=1:boxcolor=black@0.35:boxborderw=20:x=(w-text_w)/2:y={260 + i * 100}")
    if donate:
        out.append(f"drawtext=fontfile='{font_file()}':text='{_esc(donate)}':fontsize=38:fontcolor=white@0.92:"
                   f"borderw=2:bordercolor=black@0.7:box=1:boxcolor=black@0.40:boxborderw=14:x=48:y=h*0.72")
    for a, b, text in credits:
        out.append(f"drawtext=fontfile='{font_file()}':text='{_esc(text)}':fontsize=30:fontcolor=white@0.88:"
                   f"borderw=2:bordercolor=black@0.6:x=(w-text_w)/2:y=h*0.62:enable='between(t,{a:.3f},{b:.3f})'")
    return out


def broll_chain(idx, k, path, at, dur):
    """B-roll laid over the vertical frame: the clip/photo fitted inside 1080x1920 over a blurred copy of itself."""
    r = subprocess.run([FFPROBE, "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height", "-of", "csv=p=0",
                        path], capture_output=True, text=True)
    try:
        w, h = (int(x) for x in r.stdout.strip().split(",")[:2])
    except ValueError:
        w, h = 16, 9
    fit = "scale=1080:-2" if w * 1920 >= h * 1080 else "scale=-2:1920"
    return (f"[{idx}:v]split=2[bg{k}][fg{k}];[bg{k}]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,"
            f"boxblur=25:2,eq=brightness=-0.15[bgb{k}];[fg{k}]{fit}[fgs{k}];[bgb{k}][fgs{k}]overlay=(W-w)/2:(H-h)/2,"
            f"fps=30,setsar=1,format=yuv420p,setpts=PTS-STARTPTS+{at:.3f}/TB[b{k}]")


def _opt(args, flag, default=None, cast=str, multi=False):
    vals = []
    while flag in args:
        i = args.index(flag)
        vals.append(cast(args[i + 1]))
        del args[i:i + 2]
    return vals if multi else (vals[-1] if vals else default)


def keep_ranges(t_in, t_out, removes):
    """[in, out] minus the removed 'a-b' ranges -> list of (start, end)."""
    ranges = [(t_in, t_out)]
    for r in removes:
        a, b = (float(x) for x in r.split("-"))
        nxt = []
        for s, e in ranges:
            if b <= s or a >= e:
                nxt.append((s, e))
                continue
            if a > s:
                nxt.append((s, a))
            if b < e:
                nxt.append((b, e))
        ranges = nxt
    return [(s, e) for s, e in ranges if e - s > 0.2]


def duration(path):
    r = subprocess.run([FFPROBE, "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path],
                       capture_output=True, text=True)
    return float(r.stdout.strip() or 0)


def main():
    """Extra options (all optional):
      --in S --out E        keep only S..E seconds (bookends: greeting .. goodbye)
      --remove A-B          drop a stray stretch inside (repeatable)
      --crop X              landscape source -> vertical 9:16 crop centred at X (0..1 of the width, default 0.5)
      --no-title            no title lines (otherwise at least one line is required/defaulted)
      --broll "file|at|dur|clip_in|credit"   cutaway while the voice continues; at = seconds in the SOURCE clip,
                            credit = optional source name shown on screen (third-party footage) (repeatable)
    """
    args = sys.argv[1:]
    donate = _opt(args, "--donate")
    t_in = _opt(args, "--in", 0.0, float)
    t_out = _opt(args, "--out", None, float)
    removes = _opt(args, "--remove", multi=True)
    crop = _opt(args, "--crop", None, float)
    brolls = _opt(args, "--broll", multi=True)
    blurs = _opt(args, "--blur", multi=True)
    no_title = "--no-title" in args
    args = [a for a in args if a != "--no-title"]
    src, dst, *lines = args
    if not lines and not no_title:
        lines = ["Buenos d\u00edas \u041a\u0438\u0457\u0432"]

    rotation = get_rotation(src)
    print(f"source display-matrix rotation flag: {rotation} (ffmpeg autorotate applies this before our filters run)")

    ranges = keep_ranges(t_in, t_out if t_out is not None else duration(src), removes)

    def to_out(t):
        acc = 0.0
        for s, e in ranges:
            if t < s:
                return acc
            if t <= e:
                return acc + t - s
            acc += e - s
        return acc

    base = (f"crop=ih*9/16:ih:(iw-ih*9/16)*{crop}:0," if crop is not None else "") + BASE
    extra_inputs, broll_parts, overlays, credits = [], [], [], []
    for k, spec in enumerate(brolls):
        f, at, dur, *rest = spec.split("|")
        clip_in = float(rest[0]) if rest and rest[0] else 0.0
        credit = rest[1] if len(rest) > 1 and rest[1] else None
        at_o, dur = to_out(float(at)), float(dur)
        if f.lower().endswith(PHOTO_EXT):
            extra_inputs += ["-loop", "1", "-framerate", "30", "-t", f"{dur:.3f}", "-i", f]
        else:
            extra_inputs += ["-ss", f"{clip_in:.3f}", "-t", f"{dur:.3f}", "-i", f]
        broll_parts.append(broll_chain(k + 1, k, f, at_o, dur))
        overlays.append((k, at_o, dur))
        if credit:
            credits.append((at_o, at_o + dur, credit))
    parts, cat = [], ""
    for k, (s, e) in enumerate(ranges):
        d = e - s
        parts.append(f"[0:v]trim=start={s:.3f}:end={e:.3f},setpts=PTS-STARTPTS[v{k}]")
        parts.append(f"[0:a]atrim=start={s:.3f}:end={e:.3f},asetpts=PTS-STARTPTS,afade=t=in:st=0:d=0.03,"
                     f"afade=t=out:st={max(0, d - 0.04):.3f}:d=0.04[a{k}]")
        cat += f"[v{k}][a{k}]"
    total = sum(e - s for s, e in ranges)
    parts.append(f"{cat}concat=n={len(ranges)}:v=1:a=1[vc0][ac]")
    lbl = "vc0"
    for j, spec in enumerate(blurs):  # "x0,y0,x1,y1" fractions of the SOURCE frame (plates / faces), whole clip
        x0, y0, x1, y1 = (float(v) for v in spec.split(","))
        parts.append(f"[{lbl}]split=2[bm{j}][bc{j}];[bc{j}]crop=iw*{x1 - x0:.4f}:ih*{y1 - y0:.4f}:iw*{x0:.4f}:ih*{y0:.4f},"
                     f"boxblur=26:4[bb{j}];[bm{j}][bb{j}]overlay=W*{x0:.4f}:H*{y0:.4f}[vc{j + 1}]")
        lbl = f"vc{j + 1}"
    parts.append(f"[{lbl}]{base},fps=30,format=yuv420p[vb]")
    parts += broll_parts
    last = "vb"
    for k, at_o, dur in overlays:
        parts.append(f"[{last}][b{k}]overlay=0:0:eof_action=pass:enable='between(t,{at_o:.3f},{at_o + dur:.3f})'[vo{k}]")
        last = f"vo{k}"
    texts = text_filters(lines, donate, credits)
    parts.append(f"[{last}]" + (",".join(texts) + "," if texts else "")
                 + f"fade=t=in:st=0:d=0.25,fade=t=out:st={max(0, total - 0.4):.3f}:d=0.4[v]")
    parts.append(f"[ac]loudnorm=I=-16:TP=-1.5:LRA=11,aresample=44100,afade=t=out:st={max(0, total - 0.4):.3f}:d=0.4[a]")
    print(f"keeping {len(ranges)} range(s), {total:.1f}s: {[(round(s, 2), round(e, 2)) for s, e in ranges]}")
    cmd = [FFMPEG, "-y", "-i", src, *extra_inputs,
           "-filter_complex", ";".join(parts), "-map", "[v]", "-map", "[a]",
           "-r", "30",
           "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p",
           "-c:a", "aac", "-b:a", "128k",
           "-movflags", "+faststart",
           dst]
    print("running:", " ".join(cmd))
    res = subprocess.run(cmd, capture_output=True, text=True)
    print(res.stderr[-2000:])
    print("SUCCESS" if res.returncode == 0 else "FAILED")


if __name__ == "__main__":
    main()
