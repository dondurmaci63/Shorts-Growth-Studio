"""The video editor: turns the engine's plain render into a lively Short.

One ffmpeg pass adds the 2-second hook (big title, zoom punch, whoosh), styled captions, zoom punches
and shakes on sentence starts, stickers on key words, sound effects, music ducked under the voice,
and the channel logo watermark with a short end card.

A quality check then looks for black or frozen frames, long silences and length problems. If anything
fails the caller keeps the engine's own video, so editing can't block an upload.
"""
from __future__ import annotations

import logging
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

import requests

from . import config, languages, media, style

log = logging.getLogger("shortsbot")
_NO_WINDOW = (0x08000000 | 0x00004000) if sys.platform == "win32" else 0  # no console, below normal priority
W, H, FPS = 1080, 1920, 30
STICKER_SECONDS = 1.3
OUTRO_SECONDS = 2.5
END_COLOR = "0xFFD54F"  # "subscribe" line on the end card
# Fast preset: the target PC is weak, and YouTube re-encodes every upload anyway.
X264 = ["-c:v", "libx264", "-preset", "superfast", "-crf", "23", "-pix_fmt", "yuv420p"]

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


def find_ffmpeg(cfg: dict) -> str | None:
    """The ffmpeg that comes with the video engine, else one on PATH."""
    folder = (cfg.get("moneyprinter", {}).get("folder") or "").strip()
    if folder:
        root = Path(folder)
        for pattern in (".venv/Lib/site-packages/imageio_ffmpeg/binaries/ffmpeg*",
                        ".venv/lib/python*/site-packages/imageio_ffmpeg/binaries/ffmpeg*",
                        "venv/Lib/site-packages/imageio_ffmpeg/binaries/ffmpeg*",
                        "lib/ffmpeg/ffmpeg*", "ffmpeg*.exe"):
            for p in sorted(root.glob(pattern)):
                if p.is_file() and not p.name.endswith((".txt", ".md")):
                    return str(p)
    return shutil.which("ffmpeg")


def _threads(cfg: dict) -> str:
    return str(max(1, min(16, int(cfg.get("moneyprinter", {}).get("threads", 2) or 2))))


def has_filters(ffmpeg: str, *names: str) -> bool:
    try:
        out = run([ffmpeg, "-hide_banner", "-filters"], timeout=30).stdout
    except (OSError, subprocess.SubprocessError):
        return False
    return all(re.search(rf"\s{re.escape(n)}\s", out) for n in names)


def available(cfg: dict) -> bool:
    """True when this PC's ffmpeg can do the full edit (libass captions etc.)."""
    ff = find_ffmpeg(cfg)
    return bool(ff) and has_filters(ff, "ass", "zoompan", "sidechaincompress", "amix")


def font_choice(cfg: dict, ch: dict, st: dict) -> tuple[Path | None, str, bool]:
    """(font file, ASS family, bold) that can write the channel's language."""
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
                stickers_on: bool, sfx_on: bool, hook_seconds: float) -> dict:
    """Decide where punches, shakes, stickers and sound effects go (balanced, never crowded)."""
    per10 = max(duration, 1.0) / 10.0
    want_stickers = int(round(fx["stickers"] * per10)) if stickers_on else 0
    want_punch = int(round(fx["punch"] * per10))
    want_shake = int(round(fx["shake"] * per10))
    want_sfx = max(1, int(round(fx["sfx"] * per10 / 3))) if sfx_on else 0

    starts = [c["start"] for i, c in enumerate(cues)
              if i == 0 or re.search(r"[.!?…]\s*$", cues[i - 1]["text"])]
    starts = [t for t in starts if hook_seconds + 0.3 < t < duration - 1.5]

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
            if c["start"] < hook_seconds or c["start"] > duration - 2.0:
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
        chains.append(brand_graph.replace("[0:v]", v))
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
    err = run([ffmpeg, "-hide_banner", "-i", str(path)], timeout=60).stderr or ""
    m = re.search(r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)", err)
    return int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3)) if m else 0.0


# ------------------------------------------------------------------ channel logo and end card
def logo_path(ch: dict, thumbnail_url: str = "") -> Path | None:
    """The channel's YouTube picture, downloaded once a week."""
    dest = config.channel_dir(ch["id"]) / "logo.jpg"
    fresh = dest.exists() and time.time() - dest.stat().st_mtime < 7 * 86400
    if thumbnail_url.startswith("https://") and not fresh:
        try:
            r = requests.get(thumbnail_url, timeout=20)
            if r.status_code == 200 and len(r.content) > 500:
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(r.content)
        except requests.RequestException as e:
            log.info("Channel logo download failed: %s", e)
    return dest if dest.exists() else None


def _brand_files(cfg: dict, ch: dict, work: Path, title: str, thumbnail_url: str) -> dict:
    """Copy the logo, font and texts the branding filter needs into `work` (short relative names:
    a Windows ':' cannot appear inside a filter graph)."""
    logo = logo_path(ch, thumbnail_url)
    code = ch.get("content_language", "en")
    folder = (cfg.get("moneyprinter", {}).get("folder") or "").strip()
    font = Path(folder) / "resource" / "fonts" / languages.lang(code)["font"] if folder else None
    res = {"logo": "", "font": "", "tmp": []}
    if logo:
        res["logo"] = "brand_logo.jpg"
        shutil.copy2(logo, work / res["logo"])
        res["tmp"].append(work / res["logo"])
    if ch.get("outro", True) and font and font.exists():
        res["font"] = "brand_font" + font.suffix
        shutil.copy2(font, work / res["font"])
        name = title or ch.get("youtube_title") or ch.get("name", "")
        (work / "brand_name.txt").write_text(name[:40], encoding="utf-8")
        (work / "brand_sub.txt").write_text(languages.SUBSCRIBE.get(code, languages.SUBSCRIBE["en"]),
                                            encoding="utf-8")
        res["tmp"] += [work / res["font"], work / "brand_name.txt", work / "brand_sub.txt"]
    return res


def brand_filter(dur: float, watermark: bool, outro: bool, font: str = "", logo: str = "",
                 source: str = "[0:v]") -> str:
    """Filter chain from `source` to [vout] ('' when there is nothing to add). `logo` is its input label."""
    start = max(0.0, dur - OUTRO_SECONDS)
    chains, last = [], source
    if outro:
        chains.append(f"{last}drawbox=x=0:y=ih*0.36:w=iw:h=ih*0.28:color=black@0.6:t=fill:"
                      f"enable='gte(t,{start:.2f})'[b1]")
        last = "[b1]"
    if logo and (watermark or outro):
        mask = "geq=r='r(X,Y)':g='g(X,Y)':b='b(X,Y)':a='if(lte(hypot(X-W/2,Y-H/2),W/2-1),255,0)'"
        chains.append(f"{logo}scale=240:240,format=rgba,{mask},split={int(watermark) + int(outro)}"
                      + ("[lw]" if watermark else "") + ("[lo]" if outro else ""))
        if watermark:
            chains.append("[lw]scale=110:110,colorchannelmixer=aa=0.8[lw2]")
            chains.append(f"{last}[lw2]overlay=W-w-40:70:enable='lt(t,{start:.2f})'[b2]")
            last = "[b2]"
        if outro:
            chains.append(f"{last}[lo]overlay=(W-w)/2:H*0.38:enable='gte(t,{start:.2f})'[b3]")
            last = "[b3]"
    if outro and font:
        common = f"fontfile='{font}':x=(w-text_w)/2:enable='gte(t,{start:.2f})'"
        chains.append(f"{last}drawtext=textfile='brand_name.txt':fontsize=66:fontcolor=white:y=h*0.53:{common}[b4]")
        chains.append(f"[b4]drawtext=textfile='brand_sub.txt':fontsize=54:fontcolor={END_COLOR}:y=h*0.59:{common}[b5]")
        last = "[b5]"
    if last == source:
        return ""
    chains[-1] = chains[-1].rsplit("[", 1)[0] + "[vout]"
    return ";".join(chains)


def brand(cfg: dict, ch: dict, video: Path, channel_title: str = "", thumbnail_url: str = "") -> bool:
    """Watermark/end card on an unedited video, in place (used when the full edit failed).
    True if it was changed; on any problem the original is kept."""
    watermark, outro = bool(ch.get("watermark", True)), bool(ch.get("outro", True))
    ffmpeg = find_ffmpeg(cfg)
    if not (watermark or outro) or not ffmpeg:
        return False
    work = video.parent
    out = work / (video.stem + ".brand.mp4")
    tmp = [out]
    try:
        dur = duration(ffmpeg, video)
        if dur < 4:
            return False
        files = _brand_files(cfg, ch, work, channel_title, thumbnail_url)
        tmp += files["tmp"]
        for font in dict.fromkeys([files["font"], ""]):  # again without text if ffmpeg has no font support
            graph = brand_filter(dur, watermark, outro, font, "[1:v]" if files["logo"] else "")
            if not graph:
                return False
            logo_in = ["-i", files["logo"]] if files["logo"] else []
            p = run([ffmpeg, "-hide_banner", "-loglevel", "error", "-y", "-i", video.name, *logo_in,
                     "-filter_complex", graph, "-map", "[vout]", "-map", "0:a?", *X264,
                     "-threads", _threads(cfg), "-c:a", "copy", "-shortest", "-movflags", "+faststart",
                     out.name], cwd=work, timeout=900)
            if p.returncode == 0 and out.exists() and out.stat().st_size >= 10_000:
                break
            log.warning("Branding attempt failed: %s", (p.stderr or "")[-400:])
        else:
            return False
        if abs(duration(ffmpeg, out) - dur) > 1.0:
            return False
        out.replace(video)
        return True
    except (OSError, subprocess.SubprocessError) as e:
        log.warning("Branding skipped: %s", e)
        return False
    finally:
        for f in tmp:
            f.unlink(missing_ok=True)


def render(cfg: dict, ch: dict, base: Path, narration: Path, srt_text: str, plan: dict, out: Path,
           channel_title: str = "", thumbnail_url: str = "", music: Path | None = None) -> dict:
    """Edit `base` into `out`. Returns {"ok": bool, "error": str, "events": {...}}."""
    ffmpeg = find_ffmpeg(cfg)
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
                             bool(ch.get("sfx", True)), hook_seconds if hook_text else 0.8)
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

        brand_graph = ""
        watermark, outro = bool(ch.get("watermark", True)), bool(ch.get("outro", True))
        if watermark or outro:
            files = _brand_files(cfg, ch, work, channel_title, thumbnail_url)
            tmp += files["tmp"]
            label = ""
            if files["logo"]:
                inputs.append(["-i", files["logo"]])  # one frame: overlay repeats it
                label = f"[{len(inputs) - 1}:v]"
            brand_graph = brand_filter(dur, watermark, outro and not loop, files["font"], label)

        graph = build_graph(n, events, dur, base_dur, fx["music"] * float(ch.get("bgm_volume", 0.15)) / 0.15,
                            brand_graph, loop, bool(drawn))
        (work / "edit_graph.txt").write_text(graph, encoding="utf-8")  # kept for bug reports, tiny
        tmp_out = work / (out.stem + ".edit.mp4")
        tmp.append(tmp_out)
        cmd = [ffmpeg, "-hide_banner", "-loglevel", "error", "-y"]
        for part in inputs:
            cmd += part
        cmd += ["-filter_complex", graph, "-map", "[vout]", "-map", "[aout]", "-t", f"{dur:.2f}",
                *X264, "-r", str(FPS), "-threads", _threads(cfg), "-c:a", "aac", "-b:a", "384k", "-ar", "48000", "-movflags", "+faststart", tmp_out.name]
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
    ffmpeg = find_ffmpeg(cfg)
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
    ffmpeg = find_ffmpeg(cfg)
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
