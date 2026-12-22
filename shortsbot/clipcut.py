"""Shorts cut from a long video file the owner picks, reframed to 9:16.

Moments:   loudness + scene changes, plus the transcript when speech recognition is installed.
Reframing: follows the moving / detailed part of the picture (tiny frames analysed with ffmpeg, no AI).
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

def _run(cmd: list[str], cwd: Path | None = None, timeout: int = 3600):
    return edit.run(cmd, cwd=cwd, timeout=timeout)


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
