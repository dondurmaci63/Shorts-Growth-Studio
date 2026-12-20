"""Long videos (landscape, chapters), teasers and clips cut from long videos, vertical reframing.

Long video:  plan with chapters -> one engine render per chapter (exact chapter times) -> joined with
             crossfades and chapter title cards -> brand -> 1280x720 thumbnail -> chapters in the description.
Teaser:      the strongest 30-60 s of a long video, reframed to 9:16, own hook + title, ends with
             "full video on the channel", links the long video.
Clips:       more Shorts from the strongest moments (our own long videos, or any long video file
             the owner picks: loudness + scene changes, plus the transcript when speech recognition is installed).
Reframing:   follows the moving / detailed part of the picture (tiny frames analysed with ffmpeg, no AI).
"""

from __future__ import annotations

import json
import logging
import re
import shutil
import subprocess
import sys
from pathlib import Path

from . import brand, edit, policy
from .llm import LLM

log = logging.getLogger("shortsbot")
WPM = 150  # spoken words per minute

LONG_SCHEMA = {
    "type": "object",
    "properties": {
        "topic": {"type": "string"},
        "title": {"type": "string"},
        "title_b": {"type": "string"},
        "description": {"type": "string"},
        "tags": {"type": "array", "items": {"type": "string"}},
        "hashtags": {"type": "array", "items": {"type": "string"}},
        "thumbnail_text": {"type": "string"},
        "sensitive": {"type": "string", "enum": ["none", "health", "finance", "legal", "news"]},
        "chapters": {"type": "array", "items": {"type": "object", "properties": {
            "title": {"type": "string"}, "script": {"type": "string"},
            "search_terms": {"type": "array", "items": {"type": "string"}}},
            "required": ["title", "script", "search_terms"], "additionalProperties": False}},
        "teaser": {"type": "object", "properties": {
            "chapter": {"type": "integer"}, "hook_text": {"type": "string"}, "title": {"type": "string"},
            "description": {"type": "string"}},
            "required": ["chapter", "hook_text", "title", "description"], "additionalProperties": False},
        "clip_chapters": {"type": "array", "items": {"type": "integer"}},
    },
    "required": ["topic", "title", "title_b", "description", "tags", "hashtags", "thumbnail_text", "sensitive",
                 "chapters", "teaser", "clip_chapters"],
    "additionalProperties": False,
}


def plan_long(llm: LLM, ch: dict, d, report_lang: str, minutes: int = 6) -> dict:
    """One long video with an intro, 3-6 main chapters and a conclusion."""
    from . import brain
    lang_name = brain._content_lang_name(ch)
    words = max(300, int(minutes * WPM))
    used = [r["topic"] for r in d.query("SELECT topic FROM videos ORDER BY id DESC LIMIT 40")]
    perf = brain.table(brain.performance_table(d, 60)[:10], ["title", "views_per_hour"], {"title": 70})
    no_persona = ch.get("sensitive_guard", True) and policy.sensitive_kind(ch.get("niche", "")) in (
        "health", "finance", "legal")
    system = (f"You are the head writer of a YouTube channel in {lang_name} about \"{ch['niche']}\". "
              "You write one long, well-structured landscape video that keeps viewers watching. Accurate, "
              "advertiser-friendly, original (never copy other creators).\n"
              + ("Neutral factual narrator, no character." if no_persona else brain.persona_text(ch)))
    prompt = (
        f"DATA: our best Shorts recently: {perf}\nTopics already used: {json.dumps(used[:30], ensure_ascii=False)}\n"
        + (f"Owner's rules: {ch.get('custom_instructions')}\n" if ch.get("custom_instructions") else "")
        + f"\nRULES:\n- Everything in {lang_name}. Total script about {words} words ({minutes} minutes).\n"
        "- chapters: first is the intro (a strong hook in the first 10 seconds and what the viewer will learn),"
        " then 3-6 main chapters, last is the conclusion with a call to subscribe. Each chapter: a short title,"
        " its spoken script (no headings, no stage directions), and 4-10 ENGLISH stock footage search terms"
        " (2-4 words, filmable, in script order, landscape footage).\n"
        "- title (max 90 chars) and title_b (a clearly different second title for an A/B test).\n"
        "- description: 3-5 lines, no hashtags, no timestamps (the app adds chapter times).\n"
        "- thumbnail_text: 2-4 bold words for the thumbnail.\n"
        "- teaser: the chapter index (0-based, not the intro) with the most surprising 30-60 seconds, a 2-5 word"
        " hook_text, a Shorts title (max 70) and a 1-2 line description inviting to watch the full video.\n"
        "- clip_chapters: up to 3 other chapter indexes that work alone as Shorts, best first.\n"
        "- sensitive: health / finance / legal / news if it touches that area, else none.\n"
        + policy.banned_rule(ch)
    )
    plan = llm.json(system, prompt, LONG_SCHEMA)
    plan["chapters"] = [c for c in plan.get("chapters") or [] if (c.get("script") or "").strip()][:8]
    if len(plan["chapters"]) < 3:
        raise RuntimeError("the AI returned too few chapters")
    plan["no_persona"] = no_persona
    plan["sensitive"] = plan.get("sensitive") if plan.get("sensitive") in policy.SENSITIVE else ""
    return plan


def chapter_lines(titles: list[str], durations: list[float]) -> str:
    """YouTube chapters: start at 0:00, at least 3, each >= 10 seconds (short ones join their neighbour)."""
    merged: list[list] = []
    for title, dur in zip(titles, durations):
        if merged and merged[-1][1] < 10:  # the previous part is too short: it absorbs this one
            merged[-1][1] += dur
        else:
            merged.append([title, dur])
    if len(merged) > 1 and merged[-1][1] < 10:  # a short last part joins the one before
        merged[-2][1] += merged.pop()[1]
    out, t = [], 0.0
    for title, dur in merged:
        m, s = divmod(int(t), 60)
        h, m = divmod(m, 60)
        stamp = f"{h}:{m:02d}:{s:02d}" if h else f"{m}:{s:02d}"
        out.append(f"{stamp} {title.strip()[:60]}")
        t += dur
    return "\n".join(out) if len(out) >= 3 else ""


def _run(cmd: list[str], cwd: Path | None = None, timeout: int = 3600):
    return edit.run(cmd, cwd=cwd, timeout=timeout)


def join_chapters(cfg: dict, ch: dict, parts: list[Path], titles: list[str], out: Path) -> list[float]:
    """Crossfade the chapter videos and show each chapter's title for 2.5 s. Returns chapter lengths."""
    ffmpeg = brand.find_ffmpeg(cfg)
    if not ffmpeg:
        raise RuntimeError("ffmpeg not found")
    durs = [edit.duration(ffmpeg, p) for p in parts]
    fade = 0.5
    work = out.parent
    st_font, family, _bold = edit.font_choice(cfg, ch, {"font": "BeVietnamPro-Bold.ttf"})
    font_name = ""
    if st_font:
        font_name = "chap_font" + st_font.suffix
        shutil.copy2(st_font, work / font_name)
    cmd = [ffmpeg, "-hide_banner", "-loglevel", "error", "-y"]
    for p in parts:
        cmd += ["-i", str(p)]
    chains = []
    for i in range(len(parts)):
        label = f"[{i}:v]scale=1920:1080:force_original_aspect_ratio=decrease,pad=1920:1080:(ow-iw)/2:(oh-ih)/2," \
                f"setsar=1,fps=30,format=yuv420p"
        if font_name and i > 0:  # chapter card (not on the intro)
            (work / f"chap{i}.txt").write_text(titles[i][:60], encoding="utf-8")
            label += (f",drawbox=x=0:y=ih*0.80:w=iw:h=ih*0.11:color=black@0.55:t=fill:enable='lt(t,2.5)',"
                      f"drawtext=fontfile={font_name}:textfile=chap{i}.txt:fontsize=56:fontcolor=white:"
                      f"x=(w-text_w)/2:y=h*0.83:enable='lt(t,2.5)'")
        chains.append(label + f"[v{i}]")
        chains.append(f"[{i}:a]aresample=44100,aformat=channel_layouts=stereo[a{i}]")
    v, a, offset = "[v0]", "[a0]", 0.0
    for i in range(1, len(parts)):
        offset += durs[i - 1] - fade
        chains.append(f"{v}[v{i}]xfade=transition=fade:duration={fade}:offset={offset:.2f}[vx{i}]")
        chains.append(f"{a}[a{i}]acrossfade=d={fade}[ax{i}]")
        v, a = f"[vx{i}]", f"[ax{i}]"
    threads = str(max(1, min(16, int(cfg.get("moneyprinter", {}).get("threads", 2) or 2))))
    cmd += ["-filter_complex", ";".join(chains), "-map", v, "-map", a, "-c:v", "libx264", "-preset", "veryfast",
            "-crf", "22", "-threads", threads, "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", out.name]
    p = _run(cmd, cwd=work)
    for f in list(work.glob("chap*.txt")) + ([work / font_name] if font_name else []):
        f.unlink(missing_ok=True)
    if p.returncode != 0 or not out.exists():
        raise RuntimeError("joining chapters failed: " + (p.stderr or "")[-400:])
    # chapter lengths as seen in the final video (each crossfade takes `fade` from the earlier chapter)
    return [d - (fade if i < len(durs) - 1 else 0) for i, d in enumerate(durs)]


def thumbnail_long(cfg: dict, ch: dict, video: Path, text: str, out: Path, at: float = 20.0) -> Path | None:
    """1280x720 thumbnail: a frame + big bold text with the channel's accent colour."""
    from . import style
    ffmpeg = brand.find_ffmpeg(cfg)
    if not ffmpeg:
        return None
    st = style.resolve(ch)
    font, _fam, _b = edit.font_choice(cfg, ch, st)
    work = out.parent
    try:
        vf = "scale=1280:720:force_original_aspect_ratio=increase,crop=1280:720,eq=saturation=1.3:contrast=1.1"
        if font:
            shutil.copy2(font, work / ("thumb_font" + font.suffix))
            (work / "thumb_text.txt").write_text(text.upper()[:40], encoding="utf-8")
            vf += (f",drawtext=fontfile=thumb_font{font.suffix}:textfile=thumb_text.txt:fontsize=110:"
                   f"fontcolor=white:borderw=8:bordercolor=0x{st['outline'].lstrip('#')}:x=60:y=h-text_h-70:"
                   f"box=1:boxcolor=0x{st['accent'].lstrip('#')}@0.85:boxborderw=24")
        p = _run([ffmpeg, "-hide_banner", "-loglevel", "error", "-y", "-ss", f"{at:.1f}", "-i", str(video),
                  "-frames:v", "1", "-vf", vf, "-q:v", "3", out.name], cwd=work, timeout=120)
        if p.returncode == 0 and out.exists() and out.stat().st_size < 2_000_000:
            return out
        log.info("Long thumbnail failed: %s", (p.stderr or "")[-300:])
        return None
    finally:
        for f in work.glob("thumb_font.*"):
            f.unlink(missing_ok=True)
        (work / "thumb_text.txt").unlink(missing_ok=True)


# ------------------------------------------------------------------ reframing and highlights
def _gray_frames(ffmpeg: str, src: Path, start: float, dur: float, fps: float = 2.0,
                 w: int = 64, h: int = 36) -> list[bytes]:
    p = subprocess.run([ffmpeg, "-v", "error", "-ss", f"{start:.2f}", "-t", f"{dur:.2f}", "-i", str(src),
                        "-vf", f"fps={fps},scale={w}:{h}:flags=area,format=gray", "-f", "rawvideo", "-"],
                       capture_output=True, timeout=600, creationflags=0x08000000 if sys.platform == "win32" else 0)
    data, size = p.stdout, w * h
    return [data[i:i + size] for i in range(0, len(data) - size + 1, size)]


def track_centers(ffmpeg: str, src: Path, start: float, dur: float) -> list[float]:
    """Horizontal centre (0..1) of the interesting part, twice a second: motion + detail, smoothed."""
    w, h = 64, 36
    frames = _gray_frames(ffmpeg, src, start, dur, 2.0, w, h)
    if not frames:
        return []
    centers, prev = [], None
    for f in frames:
        col = [0.0] * w
        for y in range(h):
            row = f[y * w:(y + 1) * w]
            for x in range(1, w):
                col[x] += abs(row[x] - row[x - 1])  # detail (edges)
                if prev is not None:
                    col[x] += 2 * abs(row[x] - prev[y * w + x])  # motion counts double
        total = sum(col) or 1.0
        centers.append(sum(i * c for i, c in enumerate(col)) / total / (w - 1))
        prev = f
    out, cur = [], centers[0]
    for c in centers:  # calm camera: slow follow, small moves ignored
        if abs(c - cur) > 0.06:
            cur += (c - cur) * 0.35
        out.append(cur)
    return out


def crop_x_expr(centers: list[float], crop_w_frac: float) -> str:
    """ffmpeg expression for the crop x position that follows the centres (one point every 0.5 s)."""
    if not centers:
        return "(iw-ow)/2"
    half = crop_w_frac / 2
    pts = [min(1 - half, max(half, c)) - half for c in centers]
    expr = f"{pts[-1]:.4f}"
    for i in range(len(pts) - 2, -1, -1):
        t0, t1 = i * 0.5, (i + 1) * 0.5
        a, b = pts[i], pts[i + 1]
        expr = f"if(lt(t,{t1:.2f}),{a:.4f}+({b:.4f}-{a:.4f})*(t-{t0:.2f})/0.5,{expr})"
    return f"iw*({expr})"


def reframe(cfg: dict, src: Path, start: float, dur: float, out: Path, mode: str = "track") -> bool:
    """Cut [start, start+dur] of a landscape video into a 1080x1920 vertical clip.

    track: crop follows the action · blur: whole picture in the middle over a blurred copy.
    """
    ffmpeg = brand.find_ffmpeg(cfg)
    if not ffmpeg:
        return False
    if mode == "track":
        cw = 9 / 16 * 1080 / 1920  # crop width as a share of a 16:9 frame
        x = crop_x_expr(track_centers(ffmpeg, src, start, dur), cw)
        vf = f"scale=-2:1920,crop=1080:1920:'min(max(0,{x}),iw-ow)':0,setsar=1,fps=30"
    else:
        vf = ("split[a][b];[a]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,boxblur=20:2[bg];"
              "[b]scale=1080:-2[fg];[bg][fg]overlay=(W-w)/2:(H-h)/2,setsar=1,fps=30")
    threads = str(max(1, min(16, int(cfg.get("moneyprinter", {}).get("threads", 2) or 2))))
    p = _run([ffmpeg, "-hide_banner", "-loglevel", "error", "-y", "-ss", f"{start:.2f}", "-t", f"{dur:.2f}",
              "-i", str(src), "-vf" if mode == "track" else "-filter_complex", vf, "-c:v", "libx264",
              "-preset", "veryfast", "-crf", "21", "-threads", threads, "-c:a", "aac", "-b:a", "160k",
              "-movflags", "+faststart", str(out)], timeout=1800)
    if p.returncode != 0 or not out.exists():
        log.info("Reframe failed: %s", (p.stderr or "")[-300:])
        return False
    return True


def highlights(cfg: dict, src: Path, n: int = 3, length: float = 45.0) -> list[tuple[float, float]]:
    """Strongest moments of any long video without AI: loud + many scene changes. [(start, dur)]."""
    ffmpeg = brand.find_ffmpeg(cfg)
    if not ffmpeg:
        return []
    total = edit.duration(ffmpeg, src)
    if total < length + 5:
        return [(0.0, max(5.0, min(total, length)))] if total >= 10 else []
    p = _run([ffmpeg, "-hide_banner", "-nostats", "-i", str(src),
              "-vf", "scale=160:-2,select='gt(scene,0.35)',showinfo",  # small frames: fast scene detection
              "-af", "ebur128=metadata=1,ametadata=print:key=lavfi.r128.M", "-f", "null", "-"], timeout=3600)
    loud: dict[int, list[float]] = {}
    scenes: list[float] = []
    last_t = None
    for line in p.stderr.splitlines():
        m = re.search(r"pts_time:(\d+(?:\.\d+)?)", line)
        if "showinfo" in line and m:
            scenes.append(float(m.group(1)))
        elif "ametadata" in line and m:
            last_t = float(m.group(1))
        else:
            v = re.search(r"lavfi\.r128\.M=(-?\d+(?:\.\d+)?)", line)
            if v and last_t is not None:
                loud.setdefault(int(last_t), []).append(float(v.group(1)))
    per_sec = {s: sum(v) / len(v) for s, v in loud.items()}
    step, picks = 5, []
    for st in range(0, int(total - length), step):
        lv = [per_sec.get(s, -70) for s in range(st, int(st + length))]
        score = sum(lv) / len(lv) + 1.5 * sum(1 for x in scenes if st <= x < st + length)
        picks.append((score, float(st)))
    picks.sort(reverse=True)
    out: list[tuple[float, float]] = []
    for _score, st in picks:
        if all(abs(st - o[0]) >= length for o in out):
            out.append((st, length))
        if len(out) >= n:
            break
    return sorted(out)


def transcribe(src: Path, language: str = "") -> list[dict]:
    """Speech to text with faster-whisper (optional; [] when it isn't installed). [{start, end, text}]."""
    try:
        from faster_whisper import WhisperModel  # type: ignore
    except ImportError:
        return []
    try:
        model = WhisperModel("base", device="cpu", compute_type="int8")
        segs, _info = model.transcribe(str(src), language=language or None, vad_filter=True)
        return [{"start": s.start, "end": s.end, "text": s.text.strip()} for s in segs]
    except Exception as e:  # never break clip making because of speech recognition
        log.info("Speech recognition skipped: %s", e)
        return []


def best_windows(llm: LLM | None, segments: list[dict], n: int, length: float, lang: str) -> list[dict]:
    """With a transcript: the AI picks the strongest stand-alone moments. [{start, dur, title, hook_text}]."""
    if not segments or llm is None or not llm.ready():
        return []
    lines = [f"{s['start']:.0f}|{s['text'][:120]}" for s in segments][:400]  # compact: seconds|text
    schema = {"type": "object", "properties": {"clips": {"type": "array", "items": {"type": "object", "properties": {
        "start": {"type": "number"}, "end": {"type": "number"}, "title": {"type": "string"},
        "hook_text": {"type": "string"}}, "required": ["start", "end", "title", "hook_text"],
        "additionalProperties": False}}}, "required": ["clips"], "additionalProperties": False}
    res = llm.json("You find the most engaging stand-alone moments of a long video for YouTube Shorts.",
                   "Transcript (seconds|text):\n" + "\n".join(lines) +
                   f"\n\nPick up to {n} moments of 25-{int(length + 15)} seconds that make sense alone and start"
                   f" with a strong line. Give start/end seconds, a Shorts title (max 70) and a 2-5 word hook_text,"
                   f" in language '{lang}'.", schema)
    out = []
    for c in res.get("clips") or []:
        st, en = float(c.get("start", 0)), float(c.get("end", 0))
        if en - st >= 15:
            out.append({"start": st, "dur": min(en - st, length + 15), "title": c.get("title", "")[:90],
                        "hook_text": c.get("hook_text", "")[:48]})
    return out[:n]


def srt_window(segments: list[dict], start: float, dur: float) -> str:
    """Subtitles of one window, shifted to start at 0 (for the clip's captions)."""
    out, i = [], 1
    for s in segments:
        if s["end"] <= start or s["start"] >= start + dur:
            continue
        a, b = max(0.0, s["start"] - start), min(dur, s["end"] - start)

        def ts(x):
            h, r = divmod(x, 3600)
            m, sec = divmod(r, 60)
            return f"{int(h):02d}:{int(m):02d}:{sec:06.3f}".replace(".", ",")
        out.append(f"{i}\n{ts(a)} --> {ts(b)}\n{s['text']}\n")
        i += 1
    return "\n".join(out)
