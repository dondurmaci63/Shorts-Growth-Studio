"""Originality guard: compares a new video with the channel's older ones.

- script: word 3-gram overlap (Jaccard) with the last 60 scripts
- template: the same opening pattern or structure used again and again
- picture: a tiny perceptual hash (dHash) of 3 frames, compared with older videos
- sound: the same music track or clip set reused too soon
Everything is local and cheap: no AI calls, a few milliseconds per video.
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

SCRIPT_LIMIT = 0.35     # share of shared 3-word phrases that counts as "too similar"
FRAME_DIST = 6          # dHash bits that may differ for two frames to count as the same picture
_WORD = re.compile(r"[^\W\d_]+", re.U)


def words(text: str) -> list[str]:
    return [w.lower() for w in _WORD.findall(text or "")]


def shingles(text: str, n: int = 3) -> set[str]:
    w = words(text)
    return {" ".join(w[i:i + n]) for i in range(max(0, len(w) - n + 1))}


def jaccard(a: set, b: set) -> float:
    return len(a & b) / len(a | b) if a and b else 0.0


def opening(text: str, n: int = 3) -> str:
    return " ".join(words(text)[:n])


def structure(script: str) -> str:
    """A coarse shape of the script: number of sentences, list words, question ending."""
    sentences = [s for s in re.split(r"[.!?…]+", script or "") if s.strip()]
    listy = len(re.findall(r"\b(first|second|third|number|one|two|three|birinci|ikinci|üçüncü|bir|iki|üç)\b",
                           (script or "").lower()))
    return f"s{min(len(sentences) // 3, 6)}-l{min(listy, 3)}-q{int((script or '').strip().endswith('?'))}"


def check_script(d, script: str, n: int = 60) -> dict:
    """{'ok', 'score', 'video', 'note', 'template'}: compared with the last n scripts."""
    mine = shingles(script)
    best, best_row = 0.0, None
    rows = d.query("SELECT id, title, script FROM videos WHERE script IS NOT NULL AND status != 'failed' "
                   "ORDER BY id DESC LIMIT ?", (n,))
    for r in rows:
        s = jaccard(mine, shingles(r["script"]))
        if s > best:
            best, best_row = s, r
    note = ""
    ok = best < SCRIPT_LIMIT
    if not ok and best_row:
        note = f"script {int(best * 100)}% like '{(best_row['title'] or '')[:60]}'"
    # template repetition: the same opening words or the same structure in the last videos
    op, shape = opening(script, 2), structure(script)
    last = rows[:6]
    same_open = sum(1 for r in last if opening(r["script"], 2) == op and op)
    same_shape = sum(1 for r in last if structure(r["script"]) == shape)
    template = ""
    if same_open >= 2:
        template = f"opening '{op}' used {same_open}x recently"
    elif same_shape >= 4:
        template = f"same structure {shape} {same_shape}x recently"
    return {"ok": ok and not template, "score": round(best, 2), "video": (best_row or {}).get("id"),
            "note": "; ".join(x for x in (note, template) if x), "template": template}


def variation_hint(result: dict, title: str = "") -> str:
    """A short instruction for the next plan when the last one was too close."""
    parts = []
    if result.get("note"):
        parts.append(result["note"])
    if result.get("template"):
        parts.append("use a different opening and a different structure (not a list if the last ones were lists)")
    if title:
        parts.append(f"do not resemble: {title[:80]}")
    return "; ".join(parts)


# ------------------------------------------------------------------ picture and sound
def _flags() -> int:
    return (0x08000000 | 0x00004000) if sys.platform == "win32" else 0


def dhash(ffmpeg: str, video: Path, at: float) -> str:
    """64-bit difference hash of one frame (16 hex chars), '' on failure."""
    try:
        out = subprocess.run([ffmpeg, "-v", "error", "-ss", f"{at:.2f}", "-i", str(video), "-frames:v", "1",
                              "-vf", "scale=9:8:flags=area,format=gray", "-f", "rawvideo", "-"],
                             capture_output=True, timeout=30, creationflags=_flags()).stdout
    except (OSError, subprocess.SubprocessError):
        return ""
    if len(out) < 72:
        return ""
    bits = 0
    for y in range(8):
        row = out[y * 9:(y + 1) * 9]
        for x in range(8):
            bits = (bits << 1) | (row[x] > row[x + 1])
    return f"{bits:016x}"


def frames(ffmpeg: str, video: Path, duration: float) -> list[str]:
    if duration <= 0:
        return []
    return [h for h in (dhash(ffmpeg, video, duration * f) for f in (0.2, 0.5, 0.8)) if h]


def hamming(a: str, b: str) -> int:
    try:
        return bin(int(a, 16) ^ int(b, 16)).count("1")
    except ValueError:
        return 64


def check_media(d, fingerprint: dict, n: int = 40) -> dict:
    """Compare frames, music and clips with older videos' fingerprints."""
    notes = []
    mine = fingerprint.get("frames") or []
    clips = set(fingerprint.get("clips") or [])
    for r in d.query("SELECT id, title, fingerprint FROM videos WHERE fingerprint IS NOT NULL "
                     "ORDER BY id DESC LIMIT ?", (n,)):
        try:
            other = json.loads(r["fingerprint"])
        except ValueError:
            continue
        same = sum(1 for a in mine for b in other.get("frames") or [] if hamming(a, b) <= FRAME_DIST)
        if mine and same >= 2:
            notes.append(f"picture like '{(r['title'] or '')[:50]}'")
        oc = set(other.get("clips") or [])
        if clips and oc and len(clips & oc) / len(clips) > 0.5:
            notes.append(f"clips reused from '{(r['title'] or '')[:50]}'")
        if notes:
            break
    music = fingerprint.get("music")
    if music:
        recent = [json.loads(r["fingerprint"]).get("music") for r in d.query(
            "SELECT fingerprint FROM videos WHERE fingerprint IS NOT NULL ORDER BY id DESC LIMIT 3")]
        if music in recent:
            notes.append("same music as a very recent video")
    return {"ok": not notes, "note": "; ".join(notes)}


def recent_clip_ids(d, days: int = 30) -> set[str]:
    import time
    return {r["item"] for r in d.query("SELECT item FROM licenses WHERE kind='stock' AND added_at > ?",
                                       (time.time() - days * 86400,)) if r["item"]}


def recent_music(d, n: int = 3) -> set[str]:
    out = set()
    for r in d.query("SELECT fingerprint FROM videos WHERE fingerprint IS NOT NULL ORDER BY id DESC LIMIT ?", (n,)):
        try:
            m = json.loads(r["fingerprint"]).get("music")
        except ValueError:
            continue
        if m:
            out.add(m)
    return out
