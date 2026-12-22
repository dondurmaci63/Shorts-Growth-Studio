"""The video editor (1.3): turns the engine's plain render into a lively Short.

One ffmpeg pass adds:
  - the 2-second hook: big title text, a zoom punch and a whoosh at the very start
  - styled captions (2-5 words, pop-in, keywords in the channel's accent colour)
  - zoom punches and light shakes on sentence starts, stickers (emoji/GIF) on key words
  - sound effects, background music that ducks under the voice, a soft limiter
  - the channel logo watermark and end card (brand.py)

Then a quality check looks for black or frozen frames, long silences and length problems.
If anything fails the caller keeps the engine's own video, so editing can't block an upload.
"""
from __future__ import annotations

import logging
import re
import shutil
import subprocess
import sys
from pathlib import Path

from . import brand, languages, media, style

log = logging.getLogger("shortsbot")
_NO_WINDOW = (0x08000000 | 0x00004000) if sys.platform == "win32" else 0  # no console, below normal priority
W, H, FPS = 1080, 1920, 30
STICKER_SECONDS = 1.3

# font file -> (ASS family, bold)
FAMILIES = {
    "BeVietnamPro-Bold.ttf": ("Be Vietnam Pro", True),
    "BeVietnamPro-Medium.ttf": ("Be Vietnam Pro", False),
    "UTM Kabel KT.ttf": ("UTM Kabel KT", False),
    "Charm-Bold.ttf": ("Charm", True),
    "MicrosoftYaHeiBold.ttc": ("Microsoft YaHei", True),
    "MicrosoftYaHeiNormal.ttc": ("Microsoft YaHei", False),
    "NotoSansDevanagari-Regular.ttf": ("Noto Sans Devanagari", False),
}
# Fonts with only basic Latin + Vietnamese: safe for English and Indonesian only.
_BASIC_LATIN_FONTS = {"UTM Kabel KT.ttf", "Charm-Bold.ttf"}
_LATIN_LANGS = {"en", "tr", "es", "de", "fr", "pt", "it", "id"}
UPPER_PACKS = {"energetic", "neon", "playful"}


# ------------------------------------------------------------------ helpers
def run(cmd: list[str], cwd: Path | None = None, timeout: int = 1200) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, cwd=str(cwd) if cwd else None, capture_output=True, text=True,
                          encoding="utf-8", errors="replace", timeout=timeout, creationflags=_NO_WINDOW)


def has_filters(ffmpeg: str, *names: str) -> bool:
    try:
        out = run([ffmpeg, "-hide_banner", "-filters"], timeout=30).stdout
    except (OSError, subprocess.SubprocessError):
        return False
    return all(re.search(rf"\s{re.escape(n)}\s", out) for n in names)


def available(cfg: dict) -> bool:
    """True when this PC's ffmpeg can do the full edit (libass captions etc.)."""
    ff = brand.find_ffmpeg(cfg)
    return bool(ff) and has_filters(ff, "ass", "zoompan", "sidechaincompress", "amix")


def font_family(path: Path) -> str:
    """Family name from a .ttf/.otf 'name' table ('' if unreadable): libass finds fonts by family."""
    import struct
    try:
        data = path.read_bytes()
        if data[:4] == b"ttcf":
            data_off = struct.unpack(">I", data[12:16])[0]
        else:
            data_off = 0
        num = struct.unpack(">H", data[data_off + 4:data_off + 6])[0]
        for i in range(num):
            rec = data[data_off + 12 + i * 16: data_off + 28 + i * 16]
            if rec[:4] != b"name":
                continue
            off = struct.unpack(">I", rec[8:12])[0]
            count, str_off = struct.unpack(">HH", data[off + 2:off + 6])
            best = ""
            for j in range(count):
                pid, eid, lid, nid, ln, so = struct.unpack(">HHHHHH", data[off + 6 + j * 12: off + 18 + j * 12])
                if nid not in (1, 16):
                    continue
                raw = data[off + str_off + so: off + str_off + so + ln]
                txt = raw.decode("utf-16-be", "ignore") if pid in (0, 3) else raw.decode("latin-1", "ignore")
                if txt and (nid == 16 or not best):
                    best = txt
            return best
    except (OSError, struct.error, IndexError):
        return ""
    return ""


def font_choice(cfg: dict, ch: dict, st: dict) -> tuple[Path | None, str, bool]:
    """(font file, ASS family, bold) that can write the channel's language."""
    own = Path(ch.get("caption_font") or ch.get("brand_font") or "")
    if own.suffix.lower() in (".ttf", ".otf", ".ttc") and own.is_file():
        fam = font_family(own)
        if fam:
            return own, fam, "bold" in own.stem.lower()
    folder = Path((cfg.get("moneyprinter", {}).get("folder") or "").strip() or ".") / "resource" / "fonts"
    code = ch.get("content_language", "en")
    name = st.get("font") or "BeVietnamPro-Bold.ttf"
    if code not in _LATIN_LANGS:
        name = languages.lang(code)["font"]
    elif name in _BASIC_LATIN_FONTS and code not in ("en", "id"):
        name = "BeVietnamPro-Bold.ttf"
    if not (folder / name).exists():
        name = languages.lang(code)["font"]
    family, bold = FAMILIES.get(name, ("Be Vietnam Pro", True))
    path = folder / name
    return (path if path.exists() else None), family, bold


def parse_srt(text: str) -> list[dict]:
    def secs(s):
        h, m, rest = s.replace(",", ".").split(":")
        return int(h) * 3600 + int(m) * 60 + float(rest)
    cues = []
    for block in re.split(r"\n\s*\n", text.replace("\r", "").strip()):
        lines = [x for x in block.split("\n") if x.strip()]
        for i, line in enumerate(lines):
            m = re.match(r"(\d+:\d+:\d+[,.]\d+)\s*-->\s*(\d+:\d+:\d+[,.]\d+)", line)
            if m:
                body = " ".join(lines[i + 1:]).strip()
                if body:
                    cues.append({"start": secs(m.group(1)), "end": secs(m.group(2)), "text": body})
                break
    return cues


def chunk_cues(cues: list[dict], max_words: int = 5) -> list[dict]:
    """Split long cues into 2-5 word captions, timed by text length."""
    out = []
    for c in cues:
        words = c["text"].split()
        if len(words) <= max_words:
            out.append(dict(c))
            continue
        n = -(-len(words) // max_words)
        size = -(-len(words) // n)
        parts = [words[i:i + size] for i in range(0, len(words), size)]
        total = sum(len(" ".join(p)) for p in parts) or 1
        t = c["start"]
        for p in parts:
            dur = (c["end"] - c["start"]) * len(" ".join(p)) / total
            out.append({"start": t, "end": t + dur, "text": " ".join(p)})
            t += dur
    return out


def _ass_color(hex_color: str, alpha: int = 0) -> str:
    h = (hex_color or "#FFFFFF").lstrip("#")
    r, g, b = h[0:2], h[2:4], h[4:6]
    return f"&H{alpha:02X}{b}{g}{r}".upper()


def _ass_time(t: float) -> str:
    t = max(0.0, t)
    cs = int(round(t * 100))
    return f"{cs // 360000}:{cs // 6000 % 60:02d}:{cs // 100 % 60:02d}.{cs % 100:02d}"


def _esc(text: str) -> str:
    return text.replace("\\", "/").replace("{", "(").replace("}", ")").replace("\n", " ")


def _stem(word: str) -> str:
    w = re.sub(r"[^\w]", "", word.lower())
    return w[:5] if len(w) > 5 else w


# ------------------------------------------------------------------ planning
def plan_events(cues: list[dict], duration: float, emphasis: list[dict], fx: dict,
                stickers_on: bool, sfx_on: bool, hook_seconds: float, budget_seconds: float = 0.0) -> dict:
    """Decide where punches, shakes, stickers and sound effects go (balanced, never crowded)."""
    per10 = max(duration, budget_seconds, 1.0) / 10.0
    want_stickers = int(round(fx["stickers"] * per10)) if stickers_on else 0
    want_punch = int(round(fx["punch"] * per10))
    want_shake = int(round(fx["shake"] * per10))
    want_sfx = max(1, int(round(fx["sfx"] * per10 / 3))) if sfx_on else 0

    starts = [c["start"] for i, c in enumerate(cues)
              if i == 0 or budget_seconds or re.search(r"[.!?…]\s*$", cues[i - 1]["text"])]
    starts = [t for t in starts if hook_seconds + 0.3 < t < duration - (0.8 if budget_seconds else 1.5)]

    def spaced(times, gap, limit, taken=()):
        picked = []
        for t in sorted(times):
            if len(picked) >= limit:
                break
            if all(abs(t - x) >= gap for x in list(picked) + list(taken)):
                picked.append(t)
        return picked

    moments = []  # emphasis words found in the captions
    used = set()
    for e in emphasis or []:
        stem = _stem(e.get("word", ""))
        if not stem:
            continue
        for c in cues:
            if c["start"] < hook_seconds or c["start"] > duration - (1.0 if budget_seconds else 2.0):
                continue
            words = c["text"].split()
            hit = next((i for i, w in enumerate(words) if _stem(w) == stem), None)
            if hit is not None and (c["start"], stem) not in used:
                frac = hit / max(1, len(words))
                t = c["start"] + (c["end"] - c["start"]) * frac
                moments.append({"t": round(t, 2), "word": e.get("word", ""), "emoji": e.get("emoji", ""),
                                "sfx": e.get("sfx", "pop")})
                used.add((c["start"], stem))
                break
    moments.sort(key=lambda m: m["t"])

    sticker_times = spaced([m["t"] for m in moments], STICKER_SECONDS + 1.2, want_stickers)
    stickers = [m for m in moments if m["t"] in sticker_times]
    punches = spaced(starts, 2.5, want_punch)
    shakes = spaced([m["t"] for m in moments if m["sfx"] in ("boom", "rise")] + starts, 4.0, want_shake, punches)

    sounds: list[dict] = []  # 2.0.1: only where the plan says a sound belongs to what is told; "pop" is decoration
    for m in moments:
        if len(sounds) < want_sfx and m["sfx"] in media.SFX_KINDS and m["sfx"] != "pop" \
                and all(abs(m["t"] - s["t"]) >= 5 for s in sounds):
            sounds.append({"t": m["t"], "kind": m["sfx"]})
    return {"stickers": stickers, "punches": punches, "shakes": shakes,
            "sounds": sorted(sounds, key=lambda s: s["t"]), "keywords": {_stem(m["word"]) for m in moments}}


# ------------------------------------------------------------------ ASS captions
def build_ass(cues: list[dict], st: dict, family: str, bold: bool, hook_text: str, hook_seconds: float,
              keywords: set[str], captions_on: bool = True) -> str:
    size = int(st.get("size", 82))
    accent, text, outline = _ass_color(st["accent"]), _ass_color(st["text"]), _ass_color(st["outline"])
    box = bool(st.get("box"))
    bstyle, back = (3, _ass_color("#000000", 0x60)) if box else (1, _ass_color("#000000", 0x80))
    b = -1 if bold else 0
    y = int(H * float(st.get("pos", 0.66)))
    hook_back = _ass_color(st["accent"], 0x10)
    hook_text_color = _ass_color("#111111") if st["accent"].upper() in ("#FFFFFF", "#FACC15", "#34D399",
                                                                      "#22D3EE", "#F59E0B") else text
    lines = [
        "[Script Info]", "ScriptType: v4.00+", f"PlayResX: {W}", f"PlayResY: {H}", "WrapStyle: 0",
        "ScaledBorderAndShadow: yes", "",
        "[V4+ Styles]",
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, "
        "Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, "
        "Alignment, MarginL, MarginR, MarginV, Encoding",
        f"Style: Cap,{family},{size},{text},{accent},{outline},{back},{b},0,0,0,100,100,1,0,{bstyle},"
        f"{6 if not box else 14},{2 if not box else 0},5,70,70,0,1",
        f"Style: Hook,{family},{int(size * 1.2)},{hook_text_color},{accent},{hook_back},{hook_back},{b},0,0,0,"
        f"100,100,1,0,3,22,0,5,90,90,0,1",
        "", "[Events]", "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text",
    ]
    upper = st.get("pack") in UPPER_PACKS
    if hook_text:
        ht = _esc(hook_text.upper() if upper else hook_text)
        lines.append(f"Dialogue: 1,{_ass_time(0)},{_ass_time(hook_seconds)},Hook,,0,0,0,,"
                     f"{{\\pos({W // 2},{int(H * st.get("hook_pos", 0.25))})\\fscx40\\fscy40\\t(0,180,\\fscx112\\fscy112)"
                     f"\\t(180,300,\\fscx100\\fscy100)\\fad(0,220)}}{ht}")
    if captions_on:
        mode = st.get("highlight", "keyword")
        for c in cues:
            raw = re.sub(r"[,;:]+$", "", c["text"].strip()).split()
            anim = ("\\fad(40,40)" if box else
                    "\\fscx70\\fscy70\\t(0,110,\\fscx106\\fscy106)\\t(110,180,\\fscx100\\fscy100)\\fad(30,30)")
            if mode == "word" and len(raw) > 1:
                # karaoke: the spoken word lights up in the accent colour (time split by word length)
                total = sum(len(w) + 1 for w in raw)
                t0, span = c["start"], max(0.05, c["end"] - c["start"])
                for k, w in enumerate(raw):
                    t1 = c["end"] if k == len(raw) - 1 else t0 + span * (len(w) + 1) / total
                    words = [(f"{{\\c{accent}}}{_esc(x.upper() if upper else x)}{{\\c{text}}}" if j == k
                              else _esc(x.upper() if upper else x)) for j, x in enumerate(raw)]
                    lines.append(f"Dialogue: 0,{_ass_time(t0)},{_ass_time(t1)},Cap,,0,0,0,,"
                                 f"{{\\pos({W // 2},{y}){anim if k == 0 else ''}}}{' '.join(words)}")
                    t0 = t1
                continue
            words = []
            for w in raw:
                shown = _esc(w.upper() if upper else w)
                if mode != "none" and _stem(w) in keywords:
                    shown = f"{{\\c{accent}}}{shown}{{\\c{text}}}"
                words.append(shown)
            lines.append(f"Dialogue: 0,{_ass_time(c['start'])},{_ass_time(c['end'])},Cap,,0,0,0,,"
                         f"{{\\pos({W // 2},{y}){anim}}}{' '.join(words)}")
    return "\n".join(lines) + "\n"


# ------------------------------------------------------------------ ffmpeg graph
# Every video equally loud, at the level YouTube plays back (-14 LUFS), without clipping.
LOUDNESS = "loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000"


def _zoom_expr(punches: list[float], shakes: list[float]) -> tuple[str, str]:
    z = ["0.10*max(0,1-it/0.45)"]
    z += [f"0.075*between(it,{t:.2f},{t + 0.35:.2f})*(1-(it-{t:.2f})/0.35)" for t in punches]
    z += [f"0.05*between(it,{t:.2f},{t + 0.6:.2f})" for t in shakes]
    x = "+".join(f"if(between(it,{t:.2f},{t + 0.6:.2f}),12*sin(it*75),0)" for t in shakes) or "0"
    return "1+" + "+".join(z), x


LOOP_SECONDS = 0.35


def build_graph(n_inputs: dict, events: dict, dur: float, base_dur: float, music_vol: float,
                brand_graph: str = "", loop: bool = False, drawn: bool = False) -> str:
    """n_inputs: indexes of base, narration, music, logo, stickers[], sounds[]."""
    chains = []
    v = "[0:v]"
    slow = min(1.3, (dur + 0.1) / base_dur) if base_dur > 0 and not drawn else 1.0
    if slow > 1.01:  # the voice is longer than the footage: play it slightly slower instead of a frozen picture
        v, base_dur = f"{v}setpts={slow:.4f}*PTS,", base_dur * slow
    pad = max(0.0, dur - base_dur + 0.1)
    pre = f"{v}fps={FPS},scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},setsar=1"
    if pad > 0.15:
        pre += f",tpad=stop_mode=clone:stop_duration={pad:.2f}"
    z, x = _zoom_expr(events["punches"], events["shakes"])
    if not events["punches"] and not events["shakes"]:
        chains.append(f"{pre},trim=duration={dur:.2f}[vz]")
    else:
        chains.append(f"{pre},zoompan=z='{z}':x='iw/2-(iw/zoom/2)+{x}':y='ih/2-(ih/zoom/2)':d=1:s={W}x{H}:fps={FPS}"
                      f",trim=duration={dur:.2f}[vz]")
    v = "[vz]"
    if loop and not drawn:  # footage: the first picture fades in at the very end (drawings do this themselves)
        at = max(0.0, dur - LOOP_SECONDS)
        chains.append(f"[vz]split[va][vb];[vb]trim=end_frame=1,loop=loop={int(LOOP_SECONDS * FPS) + 2}:size=1,"
                      f"setpts=N/{FPS}/TB+{at:.3f}/TB,format=yuva420p,fade=t=in:st={at:.3f}:d={LOOP_SECONDS - 1 / FPS:.3f}:alpha=1[vl];"
                      f"[va][vl]overlay=eof_action=pass:enable='gte(t,{at:.3f})'[vq]")
        v = "[vq]"
    for i, (idx, s) in enumerate(zip(n_inputs["stickers"], events["stickers"])):
        t = s["t"]
        left = i % 2 == 1
        xpos = "90" if left else "W-w-90"
        ypos = f"H*0.36-70*exp(-9*(t-{t:.2f}))"
        chains.append(f"[{idx}:v]scale=300:-1,format=rgba,fade=t=in:st=0:d=0.12:alpha=1,"
                      f"fade=t=out:st={STICKER_SECONDS - 0.25:.2f}:d=0.25:alpha=1,setpts=PTS+{t:.2f}/TB[s{i}]")
        chains.append(f"{v}[s{i}]overlay=x={xpos}:y='{ypos}':eof_action=pass:"
                      f"enable='between(t,{t:.2f},{t + STICKER_SECONDS:.2f})'[vs{i}]")
        v = f"[vs{i}]"
    chains.append(f"{v}ass=captions.ass:fontsdir=sgs_fonts[vc]")
    v = "[vc]"
    if brand_graph:
        chains.append(brand_graph.replace("[0:v]", v, 1))
        v = "[vout]"
    else:
        chains.append(f"{v}null[vout]")

    # audio: narration (master) + ducked music + sound effects
    a = f"[{n_inputs['narration']}:a]aresample=48000,aformat=channel_layouts=stereo,apad=whole_dur={dur:.2f}[nar]"
    chains.append(a)
    mix = ["[n1]"]
    keys = ["[n1]"] + ["[n2]"] * (n_inputs.get("music") is not None) + ["[n3]"] * bool(events["sounds"])
    chains.append(f"[nar]asplit={len(keys)}{''.join(keys)}" if len(keys) > 1 else "[nar]anull[n1]")
    if n_inputs.get("music") is not None:
        mi = n_inputs["music"]
        fade_in, fade_out = (0.15, 0.15) if loop else (0.6, 1.2)  # a long fade would make the restart audible
        chains.append(f"[{mi}:a]aresample=48000,aformat=channel_layouts=stereo,atrim=duration={dur:.2f},"
                      f"volume={music_vol:.3f},afade=t=in:d={fade_in},afade=t=out:st={max(0.0, dur - fade_out):.2f}:d={fade_out}[mus]")
        chains.append("[mus][n2]sidechaincompress=threshold=0.04:ratio=6:attack=15:release=350[duck]")
        mix.append("[duck]")
    fx = []
    for i, (idx, s) in enumerate(zip(n_inputs["sounds"], events["sounds"])):
        ms = int(s["t"] * 1000)
        vol = f"{s.get('gain', -20):.1f}dB"
        chains.append(f"[{idx}:a]aresample=48000,aformat=channel_layouts=stereo,volume={vol},"
                      f"adelay={ms}|{ms}[x{i}]")
        fx.append(f"[x{i}]")
    if fx:  # the effects also step back while somebody speaks
        chains.append(f"{''.join(fx)}amix=inputs={len(fx)}:normalize=0:duration=longest,apad=whole_dur={dur:.2f}[fxs]")
        chains.append("[fxs][n3]sidechaincompress=threshold=0.05:ratio=2:attack=5:release=250[fxd]")
        mix.append("[fxd]")
    if len(mix) > 1:
        chains.append(f"{''.join(mix)}amix=inputs={len(mix)}:normalize=0:duration=first,"
                      f"{LOUDNESS}[aout]")
    else:
        chains.append(f"[n1]{LOUDNESS}[aout]")
    return ";".join(chains)


SFX_BELOW = 12.0  # dB: the peak of an effect stays this far under the peak of the voice


def _peak(ffmpeg: str, path: Path) -> float:
    """The loudest moment of a sound file in dB."""
    text = run([ffmpeg, "-hide_banner", "-i", str(path), "-vn", "-af", "volumedetect", "-f", "null", "-"], timeout=60).stderr or ""
    m = re.search(r"max_volume: (-?[\d.]+) dB", text)
    return float(m[1]) if m else 0.0


def length(voice: float, cues: list[dict], loop: bool) -> float:
    """How long the video is. A looping one ends right after the last word: the silence that voices leave at
    the end would give the restart away."""
    last = cues[-1]["end"] if cues else 0.0
    return min(voice, last + 0.2) if loop and 0 <= voice - last < 2.5 else voice + 0.3


def duration(ffmpeg: str, path: Path) -> float:
    return brand.duration(ffmpeg, path)


def render(cfg: dict, ch: dict, base: Path, narration: Path, srt_text: str, plan: dict, out: Path,
           channel_title: str = "", thumbnail_url: str = "", music: Path | None = None) -> dict:
    """Edit `base` into `out`. Returns {"ok": bool, "error": str, "events": {...}}."""
    ffmpeg = brand.find_ffmpeg(cfg)
    if not ffmpeg:
        return {"ok": False, "error": "ffmpeg not found"}
    st = style.resolve(ch)
    fx = st["fx"]
    drawn = plan.get("_drawn")
    if drawn and (ch.get("caption_pos") or "auto") == "auto":
        st = dict(st, pos=0.735, hook_pos=0.16)  # the drawing is in the middle: words go above and below it
    work = out.parent
    tmp: list[Path] = []
    try:
        base_dur = duration(ffmpeg, base)
        nar_dur = duration(ffmpeg, narration)
        if base_dur < 3 or nar_dur < 3:
            return {"ok": False, "error": f"bad input length (video {base_dur:.1f}s, voice {nar_dur:.1f}s)"}
        spoken, loop = parse_srt(srt_text), bool(ch.get("loop_end", True))
        dur = length(nar_dur, spoken, loop)
        if drawn:
            dur = min(dur, base_dur)
        cues = chunk_cues(spoken, 5 if ch.get("captions") != "word" else 1)
        if not cues:
            return {"ok": False, "error": "no subtitle timings"}
        first_end = cues[0]["end"]
        hook_seconds = min(2.4, max(1.6, first_end + 0.2))
        hook_text = ""
        if ch.get("hook_intro", True):
            hook_text = (plan.get("hook_text") or "").strip() or " ".join((plan.get("hook") or "").split()[:5])
            hook_text = hook_text[:48]
        events = plan_events(cues, dur, plan.get("emphasis") or [], fx, bool(ch.get("stickers", True)),
                             bool(ch.get("sfx", True)), hook_seconds if hook_text else 0.8,
                             budget_seconds=20.0 if plan.get("preview") else 0.0)
        if drawn:  # drawn scenes move by themselves and bring their own sounds
            events.update(punches=[], shakes=[], stickers=[])
            if ch.get("sfx", True):
                events["sounds"] = plan.get("_sounds") or []

        font, family, bold = font_choice(cfg, ch, st)
        fonts_dir = work / "sgs_fonts"
        fonts_dir.mkdir(exist_ok=True)
        tmp.append(fonts_dir)
        if font:
            shutil.copy2(font, fonts_dir / font.name)
        (work / "captions.ass").write_text(
            build_ass(cues, st, family, bold, hook_text, hook_seconds, events["keywords"],
                      captions_on=ch.get("captions") != "off"), encoding="utf-8")
        tmp.append(work / "captions.ass")

        inputs: list[list[str]] = [["-i", str(base)], ["-i", str(narration)]]
        n = {"narration": 1, "stickers": [], "sounds": [], "music": None}
        if music and (not music.exists() or duration(ffmpeg, music) < 1.0):
            log.info("Music file unreadable, making the video without music: %s", music.name)
            music = None
        if music:
            inputs.append(["-stream_loop", "-1", "-i", str(music)])
            n["music"] = len(inputs) - 1
        kept_stickers = []
        for s in events["stickers"]:
            p = media.sticker(cfg, ch, s.get("emoji") or "", s.get("word") or "")
            if not p:
                continue
            media.touch(p)
            if p.suffix.lower() == ".gif":
                inputs.append(["-ignore_loop", "0", "-t", f"{STICKER_SECONDS:.2f}", "-i", str(p)])
            else:
                inputs.append(["-loop", "1", "-framerate", str(FPS), "-t", f"{STICKER_SECONDS:.2f}", "-i", str(p)])
            n["stickers"].append(len(inputs) - 1)
            kept_stickers.append(s)
        events["stickers"] = kept_stickers
        kept_sounds, voice = [], _peak(ffmpeg, narration) if events["sounds"] else 0.0
        for s in events["sounds"]:
            p = Path(s["file"]) if s.get("file") else media.sfx(cfg, ch, ffmpeg, s["kind"])
            if p:
                inputs.append(["-i", str(p)])
                n["sounds"].append(len(inputs) - 1)
                kept_sounds.append(dict(s, gain=max(-40.0, min(0.0, voice - SFX_BELOW - _peak(ffmpeg, p)))))
        events["sounds"] = kept_sounds

        brand_graph, brand_tmp = "", []
        if ch.get("watermark", True) or ch.get("outro", True):
            prep = brand.prepare(cfg, ch, work, channel_title, thumbnail_url)
            brand_tmp = prep["tmp"]
            tmp += brand_tmp
            if prep["has_logo"]:
                inputs.append(["-loop", "1", "-i", prep["logo_name"]])
            logo_idx = len(inputs) - 1
            brand_graph = brand.build_filter(dur, prep["has_logo"], bool(ch.get("watermark", True)),
                                             bool(ch.get("outro", True)) and not loop, prep["has_font"],
                                             logo=f"[{logo_idx}:v]", color=prep["color"]).replace("{ext}", prep["ext"])

        threads = str(max(1, min(16, int(cfg.get("moneyprinter", {}).get("threads", 2) or 2))))
        graph = build_graph(n, events, dur, base_dur, fx["music"] * float(ch.get("bgm_volume", 0.15)) / 0.15,
                            brand_graph, loop, bool(drawn))
        (work / "edit_graph.txt").write_text(graph, encoding="utf-8")  # kept for bug reports, tiny
        tmp_out = work / (out.stem + ".edit.mp4")
        tmp.append(tmp_out)
        cmd = [ffmpeg, "-hide_banner", "-loglevel", "error", "-y"]
        for part in inputs:
            cmd += part
        cmd += ["-filter_complex", graph, "-map", "[vout]", "-map", "[aout]", "-t", f"{dur:.2f}",
                "-c:v", "libx264", "-preset", "veryfast", "-crf", "21", "-pix_fmt", "yuv420p", "-r", str(FPS),
                "-threads", threads, "-c:a", "aac", "-b:a", "384k", "-ar", "48000", "-movflags", "+faststart", tmp_out.name]
        p = run(cmd, cwd=work)
        if p.returncode != 0 or not tmp_out.exists() or tmp_out.stat().st_size < 10_000:
            return {"ok": False, "error": (p.stderr or "ffmpeg failed")[-600:], "events": events}
        tmp_out.replace(out)
        tmp.remove(tmp_out)
        credit = media.credit_for(music) if music else ""
        return {"ok": True, "error": "", "events": events, "duration": dur, "credit": credit,
                "hook_text": hook_text}
    except (OSError, subprocess.SubprocessError, ValueError) as e:
        return {"ok": False, "error": str(e)[:600]}
    finally:
        for f in tmp:
            try:
                if f.is_dir():
                    shutil.rmtree(f, ignore_errors=True)
                else:
                    f.unlink(missing_ok=True)
            except OSError:
                pass


# ------------------------------------------------------------------ quality check
def quality_check(cfg: dict, video: Path, expected: float = 0.0) -> list[str]:
    """Problems a viewer would notice. Empty list = looks fine."""
    ffmpeg = brand.find_ffmpeg(cfg)
    if not ffmpeg or not video.exists():
        return ["video file missing"]
    issues = []
    p = run([ffmpeg, "-hide_banner", "-i", str(video), "-vf",
             "blackdetect=d=0.7:pix_th=0.08,freezedetect=n=0.001:d=4",
             "-af", "silencedetect=n=-45dB:d=2.5", "-f", "null", "-"], timeout=900)
    err = p.stderr or ""
    m = re.search(r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)", err)
    dur = int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3)) if m else 0.0
    if dur < 5:
        issues.append(f"video too short ({dur:.1f}s)")
    if expected and abs(dur - expected) > 2.0:
        issues.append(f"length {dur:.1f}s, expected {expected:.1f}s")
    if dur > 180:
        issues.append(f"longer than 3 minutes ({dur:.0f}s), not a Short")
    if not re.search(r"Stream #\d+:\d+.*Audio", err):
        issues.append("no sound")
    if not re.search(r"Stream #\d+:\d+.*Video", err):
        issues.append("no picture")
    blacks = re.findall(r"black_start:([\d.]+) black_end:([\d.]+)", err)
    black = sum(float(b) - float(a) for a, b in blacks)
    if black >= 1.0:
        issues.append(f"black frames for {black:.1f}s")
    if re.search(r"freeze_duration:\s*([\d.]+)", err):
        longest = max(float(x) for x in re.findall(r"freeze_duration:\s*([\d.]+)", err))
        if longest >= 4:
            issues.append(f"picture frozen for {longest:.1f}s")
    silences = [float(x) for x in re.findall(r"silence_duration:\s*([\d.]+)", err)]
    if silences and max(silences) >= 2.5:
        issues.append(f"silence for {max(silences):.1f}s")
    issues += opening_check(ffmpeg, video)
    return issues


def opening_check(ffmpeg: str, video: Path) -> list[str]:
    """The first 3 seconds decide whether people stay: no black picture and no dead air there."""
    p = run([ffmpeg, "-hide_banner", "-t", "3", "-i", str(video), "-vf", "blackdetect=d=0.12:pix_th=0.10",
             "-af", "silencedetect=n=-35dB:d=0.25", "-f", "null", "-"], timeout=120)
    err, out = p.stderr or "", []
    if re.search(r"black_start:", err):
        out.append("black picture in the first 3 seconds")
    m = re.search(r"silence_start:\s*(-?[\d.]+)(?:.*?silence_end:\s*([\d.]+))?", err, re.S)
    if m and float(m.group(1)) < 0.05 and (float(m.group(2)) if m.group(2) else 3.0) > 0.45:
        out.append("the video starts with silence")
    return out


# ------------------------------------------------------------------ thumbnail
def thumbnail(cfg: dict, ch: dict, base: Path, text: str, out: Path, at: float = 1.0) -> Path | None:
    """A vertical thumbnail: a frame from the video with the hook text in the channel's style."""
    ffmpeg = brand.find_ffmpeg(cfg)
    if not ffmpeg or not base.exists():
        return None
    st = style.resolve(ch)
    font, family, bold = font_choice(cfg, ch, st)
    work = out.parent
    fonts_dir = work / "sgs_thumb_fonts"
    try:
        fonts_dir.mkdir(exist_ok=True)
        if font:
            shutil.copy2(font, fonts_dir / font.name)
        big = dict(st, size=int(st.get("size", 82) * 1.25))
        ass = build_ass([], big, family, bold, text[:48], 5.0, set(), captions_on=False)
        ass = ass.replace("\\fscx40\\fscy40\\t(0,180,\\fscx112\\fscy112)\\t(180,300,\\fscx100\\fscy100)\\fad(0,220)",
                          "").replace(f"\\pos({W // 2},{int(H * 0.25)})", f"\\pos({W // 2},{int(H * 0.30)})")
        (work / "thumb.ass").write_text(ass, encoding="utf-8")
        p = run([ffmpeg, "-hide_banner", "-loglevel", "error", "-y", "-ss", f"{at:.2f}", "-i", str(base),
                 "-frames:v", "1", "-vf",
                 f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},eq=saturation=1.25:contrast=1.08,"
                 "ass=thumb.ass:fontsdir=sgs_thumb_fonts", "-q:v", "3", out.name], cwd=work, timeout=120)
        if p.returncode == 0 and out.exists() and 5_000 < out.stat().st_size < 2_000_000:
            return out
        log.info("Thumbnail failed: %s", (p.stderr or "")[-300:])
        return None
    except (OSError, subprocess.SubprocessError) as e:
        log.info("Thumbnail failed: %s", e)
        return None
    finally:
        shutil.rmtree(fonts_dir, ignore_errors=True)
        (work / "thumb.ass").unlink(missing_ok=True)


# ------------------------------------------------------------------ style preview
def preview(cfg: dict, ch: dict, out: Path, narration: Path | None = None, base: Path | None = None) -> dict:
    """A ~5 second sample in the channel's style (for the "preview style" button)."""
    ffmpeg = brand.find_ffmpeg(cfg)
    if not ffmpeg:
        return {"ok": False, "error": "ffmpeg not found"}
    work = out.parent
    work.mkdir(parents=True, exist_ok=True)
    sample = languages.SAMPLES.get(ch.get("content_language", "en"), languages.SAMPLES["en"])
    words = sample.split()
    tmp = []
    try:
        if not base or not base.exists():
            base = work / "preview_base.mp4"
            tmp.append(base)
            st = style.resolve(ch)
            c1, c2 = st["outline"].lstrip("#"), st["accent"].lstrip("#")
            p = run([ffmpeg, "-hide_banner", "-loglevel", "error", "-y", "-f", "lavfi", "-i",
                     f"gradients=s={W}x{H}:c0=0x{c1}:c1=0x{c2}:x0=0:y0=0:x1={W}:y1={H}:d=6:r={FPS}:speed=0.02",
                     "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p", base.name], cwd=work)
            if p.returncode != 0:
                run([ffmpeg, "-hide_banner", "-loglevel", "error", "-y", "-f", "lavfi", "-i",
                     f"color=c=0x{c1}:s={W}x{H}:d=6:r={FPS}", "-c:v", "libx264", "-preset", "ultrafast",
                     "-pix_fmt", "yuv420p", base.name], cwd=work)
        nar_dur = duration(ffmpeg, narration) if narration and narration.exists() else 0.0
        if nar_dur < 1:
            narration = work / "preview_silence.wav"
            tmp.append(narration)
            run([ffmpeg, "-hide_banner", "-loglevel", "error", "-y", "-f", "lavfi", "-i",
                 "anullsrc=r=44100:cl=stereo", "-t", "5.5", narration.name], cwd=work)
            nar_dur = 5.5
        step = nar_dur / max(1, len(words))
        srt, i, t = [], 1, 0.0
        for k in range(0, len(words), 3):
            part = words[k:k + 3]
            a, b = f"00:00:{t:06.3f}".replace(".", ","), f"00:00:{t + step * len(part):06.3f}".replace(".", ",")
            srt.append(f"{i}\n{a} --> {b}\n{' '.join(part)}\n")
            i += 1
            t += step * len(part)
        key = max(words, key=len).strip(".,!?")
        plan = {"preview": True, "hook_text": (ch.get("youtube_title") or ch.get("name") or "")[:30],
                "emphasis": [{"word": key, "emoji": "🤯", "sfx": "pop"},
                             {"word": words[-1].strip(".,!?"), "emoji": "🔥", "sfx": "ding"}]}
        res = render(cfg, dict(ch, outro=False), base, narration, "\n".join(srt), plan, out,
                     channel_title=ch.get("youtube_title") or ch.get("name", ""),
                     music=media.music(cfg, ch, style.resolve(ch)["music"]))
        return res
    finally:
        for f in tmp:
            f.unlink(missing_ok=True)


# ------------------------------------------------------------------ 1.4: intro / outro clips (brand kit)
def wrap_clips(cfg: dict, ch: dict, video: Path, landscape: bool = False) -> bool:
    """Put the channel's own intro / outro clip around the video (in place). True if changed."""
    intro, outro = Path(ch.get("intro_clip") or ""), Path(ch.get("outro_clip") or "")
    parts = [p for p in (intro if ch.get("intro_clip") else None, video,
                         outro if ch.get("outro_clip") else None) if p and p.is_file()]
    if len(parts) < 2:
        return False
    ffmpeg = brand.find_ffmpeg(cfg)
    if not ffmpeg:
        return False
    w, h = (1920, 1080) if landscape else (W, H)
    cmd = [ffmpeg, "-hide_banner", "-loglevel", "error", "-y"]
    chains, labels = [], ""
    for i, p in enumerate(parts):
        cmd += ["-i", str(p)]
        has_audio = "Audio:" in run([ffmpeg, "-hide_banner", "-i", str(p)], timeout=60).stderr
        chains.append(f"[{i}:v]scale={w}:{h}:force_original_aspect_ratio=decrease,pad={w}:{h}:(ow-iw)/2:(oh-ih)/2,"
                      f"setsar=1,fps={FPS},format=yuv420p[v{i}]")
        if has_audio:
            chains.append(f"[{i}:a]aresample=48000,aformat=channel_layouts=stereo[a{i}]")
        else:
            chains.append(f"anullsrc=r=44100:cl=stereo,atrim=0:{max(0.1, duration(ffmpeg, p)):.2f}[a{i}]")
        labels += f"[v{i}][a{i}]"
    chains.append(f"{labels}concat=n={len(parts)}:v=1:a=1[vout][aout]")
    out = video.with_name(video.stem + ".wrap.mp4")
    threads = str(max(1, min(16, int(cfg.get("moneyprinter", {}).get("threads", 2) or 2))))
    cmd += ["-filter_complex", ";".join(chains), "-map", "[vout]", "-map", "[aout]", "-c:v", "libx264",
            "-preset", "veryfast", "-crf", "21", "-threads", threads, "-c:a", "aac", "-b:a", "160k",
            "-movflags", "+faststart", str(out)]
    p = run(cmd)
    if p.returncode != 0 or not out.exists() or out.stat().st_size < 10_000:
        log.info("Intro/outro skipped: %s", (p.stderr or "")[-300:])
        out.unlink(missing_ok=True)
        return False
    out.replace(video)
    return True
