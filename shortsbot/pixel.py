"""Pixel animation: draws a whole Short as 8-bit scenes about technology, biology, chemistry or history.

No stock footage, no AI video, no graphics card: every frame is drawn small (270x480) with Pillow and
ffmpeg enlarges it 4x without blur. choose.py picks the scenes, `design` picks how this video looks (palette,
backdrop, framing, transitions, labels, movement) so it differs from the channel's recent ones.

A scene = {"view", "device", "event", "label", "label2", "time", "value"}; "device" is the subject shown.
"""

from __future__ import annotations

import random
import re
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw

from . import scenes_chem, scenes_common, scenes_device, scenes_more, scenes_history, scenes_life, scenes_tech
from .choose import DEVICES, EVENTS, PROMPT, TECH_VIEWS, VIEWS, scenes_for, theme_of  # noqa: F401 - part of this module
from .pixelkit import (ALWAYS, CYAN, DEFAULT_DESIGN, FPS, GOLD, H, INK, SCALE, THEMES, W, WHITE, Pal, ease,
                       hue_matrix, mix, pixel_text, text, text_w)

KINDS = {
    "outside": scenes_device.Outside, "board": scenes_tech.Board, "battery": scenes_tech.BatteryIn,
    "screen": scenes_tech.ScreenIn, "memory": scenes_tech.Memory, "signal": scenes_tech.Signal,
    "cable": scenes_tech.Cable, "lens": scenes_tech.Lens, "motor": scenes_tech.Motor,
    "network": scenes_tech.Network, "lock": scenes_tech.Lock,
    "number": scenes_common.Number, "compare": scenes_common.Compare, "timeline": scenes_common.Timeline,
    "zoom": scenes_common.Zoom,
    "cell": scenes_life.Cell, "blood": scenes_life.Blood, "organ": scenes_life.Organ, "plant": scenes_life.Plant,
    "dna": scenes_life.Dna, "animal": scenes_life.Animal, "microbe": scenes_life.Microbe,
    "atom": scenes_chem.Atom, "molecule": scenes_chem.Molecule, "flask": scenes_chem.Flask,
    "crystal": scenes_chem.Crystal, "gas": scenes_chem.Gas, "flame": scenes_chem.Flame, "sample": scenes_chem.Sample,
    "map": scenes_history.Map, "castle": scenes_history.Castle, "ship": scenes_history.Ship,
    "scroll": scenes_history.Scroll, "tool": scenes_history.Tool, "building": scenes_history.Building,
    "crowd": scenes_history.Crowd,
}

def variants(view: str) -> tuple:
    """Every composition of a view."""
    return (KINDS[view],) + scenes_more.ALTS.get(view, ())


def compositions(scenes: list[dict], look: dict) -> list[tuple]:
    """(view, composition, repeat) of every scene: a view that returns is shown in another way, and the
    compositions of the channel's last video come last."""
    seen, order, out = {}, {}, []
    last = (look.get("last") or "").split(".")
    for s in scenes:
        view = s["view"]
        if view not in order:
            order[view] = list(range(len(variants(view))))
            random.Random(f"{look.get('seed', 0)}|{view}").shuffle(order[view])
            order[view].sort(key=lambda v: f"{view}{v}" in last)
        k = seen[view] = seen.get(view, -1) + 1
        out.append((view, order[view][k % len(order[view])], k))
    return out


# ------------------------------------------------------------------ the look of one video
FIELDS = ("theme", "pal", "bg", "fr", "tr", "lb", "mv", "bd", "cp")
_KEEP = {"pal": 7, "bg": 3, "fr": 2, "tr": 3, "lb": 2, "mv": 2, "bd": 0}  # how many recent videos block a choice


def signature(look: dict, scenes: list[dict] | None = None) -> str:
    """What the channel remembers of a video; with its scenes, also which compositions they showed."""
    if scenes:
        shown = compositions(scenes, look)
        look = dict(look, cp=".".join(dict.fromkeys(f"{view}{v}" for view, v, _ in shown if len(variants(view)) > 1)))
    return "|".join(look.get(f, "") for f in FIELDS)


def design(theme: str, seed: int, recent: list[str] | None = None) -> dict:
    """The look of a video: the same topic gives the same one, recent signatures of the channel are avoided."""
    theme = theme if theme in THEMES else "tech"
    past = [dict(zip(FIELDS, s.split("|"))) for s in recent or [] if isinstance(s, str)]
    out = {"theme": theme}
    for field in FIELDS[1:-1]:  # the last one, "cp", is filled by signature()
        options = list(THEMES[theme].get(field) or ALWAYS[field])
        random.Random(f"{seed}|{field}").shuffle(options)
        keep = _KEEP[field]
        used = {p.get(field) for p in past[-keep:]} if keep else set()
        out[field] = next((x for x in options if x not in used), options[0])
    out["seed"], out["last"] = seed, (past[-1].get("cp") or "") if past else ""
    return out


# ------------------------------------------------------------------ timing
def cut_points(cues: list[dict], sentences: list[str], dur: float) -> list[float]:
    """When each sentence starts, from the voice timings (cues = [{start, end, text}])."""
    words = [len(s.split()) for s in sentences]
    total = sum(words) or 1
    cue_words = [(c["start"], c["end"], max(1, len(c["text"].split()))) for c in cues]
    have = sum(x[2] for x in cue_words) or 1
    out, acc = [], 0
    for w in words:
        target, seen, at = acc / total * have, 0, 0.0
        for a, b, n in cue_words:
            if seen + n > target + 1e-6:
                at = a + (b - a) * (target - seen) / n
                break
            seen += n
        out.append(at)
        acc += w
    if out:
        out[0] = 0.0
    return [min(x, max(0.0, dur - .5)) for x in out]


def split_sentences(script: str) -> list[str]:
    parts = [p.strip() for p in re.split(r"(?<=[.!?…。！？])\s+|\n+|(?<=[。！？])", script or "") if p.strip()]
    out: list[str] = []
    for p in parts:  # join one- and two-word fragments with the sentence before
        if out and (len(p.split()) < 3 or len(out[-1].split()) < 3) and " " in p + " ":
            out[-1] += " " + p
        else:
            out.append(p)
    return out or [script or ""]


# ------------------------------------------------------------------ on top of the art
def _frame_of(look: dict) -> Image.Image | None:
    """The still border of this video's framing (drawn once)."""
    kind = look["fr"]
    if kind == "full":
        return None
    pal = Pal(look["pal"])
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    if kind == "lens":
        d.rectangle((0, 0, W, H), fill=mix(pal.top, INK, .55) + (255,))
        d.ellipse((-33, 14, 303, 350), fill=(0, 0, 0, 0), outline=pal.soft + (255,), width=5)
    elif kind == "corners":
        for x, y, sx, sy in ((7, 30, 1, 1), (262, 30, -1, 1), (7, 372, 1, -1), (262, 372, -1, -1)):
            d.line((x, y, x + 24 * sx, y), fill=pal.a + (255,), width=3)
            d.line((x, y, x, y + 24 * sy), fill=pal.a + (255,), width=3)
    elif kind == "bands":
        for x0 in (0, W - 7):
            d.rectangle((x0, 0, x0 + 6, H), fill=pal.ground + (255,))
            for y in range(4, H, 22):
                d.rectangle((x0 + 2, y, x0 + 4, y + 9), fill=pal.a + (255,))
    else:  # plate: a museum frame
        d.rectangle((0, 0, W - 1, H - 1), outline=INK + (255,), width=9)
        d.rectangle((2, 2, W - 3, H - 3), outline=pal.ground + (255,), width=5)
        d.rectangle((9, 9, W - 10, H - 10), outline=GOLD + (255,), width=1)
        for x in (5, W - 6):
            for y in (5, H - 6):
                d.ellipse((x - 4, y - 4, x + 4, y + 4), fill=GOLD + (255,), outline=INK + (255,))
    return img


def _art(sc, t: float, scene: dict, look: dict, border) -> Image.Image:
    img = sc.frame(t)
    sc.view_of = None  # the close-up taken of this frame, so the label lines can follow it
    if type(sc) is KINDS[scene["view"]] and scene["view"] in TECH_VIEWS and scene["view"] != "outside" and sc.pal.hue:
        img = img.convert("RGB", hue_matrix(sc.pal.hue))
    # a view that comes back is also framed differently: closer, then drifting sideways
    # (a number or a comparison has no single part to go closer to, and must stay readable: it keeps its frame)
    if sc.repeat and sc.anchor:
        if scene["view"] == "molecule":  # a molecule is only itself when it is whole: barely closer
            sc.view_of = (1.1, W // 2, 180)
        elif sc.repeat % 2:
            sc.view_of = (1.45, *sc.anchor)
        else:
            sc.view_of = (1.3, int(105 + 60 * min(1, t / sc.dur)), 200)
        img = _zoom(img, *sc.view_of)
    if border is not None and not (look["fr"] == "lens" and scene["view"] in ("outside", "number", "compare", "timeline", "map", "microbe")):
        img.paste(border, (0, 0), border)
    return img


def _overlay(img, sc, t: float) -> None:
    """Time tag and part names, inside the area the Shorts buttons and captions leave free."""
    d = ImageDraw.Draw(img)
    s, look, pal = sc.s, sc.look, sc.pal
    late = 2.2 if sc.first else 0  # the hook text has the first seconds for itself
    if s.get("time") and t > late and s["view"] != "timeline":
        lab = pixel_text(s["time"])[:12]
        if lab:
            w = text_w(lab, 2) + 28
            d.rectangle((10, 40, 14 + w, 62), fill=INK)
            d.polygon([(16, 45), (16, 57), (23, 51)], fill=GOLD)
            d.polygon([(23, 45), (23, 57), (30, 51)], fill=GOLD)
            text(d, 35, 44, lab, WHITE, 2)
    if s["view"] in ("compare", "number"):
        return
    accent = CYAN if pal.light else pal.a
    for i, (key, anchor) in enumerate((("label", sc.anchor), ("label2", sc.anchor2))):
        lab = pixel_text(s.get(key) or "")[:14]
        start = late + .45 + i * .55
        if not lab or not anchor or t < start or s["view"] == "outside" and i:
            continue
        q = ease((t - start) / .3)
        if getattr(sc, "view_of", None):
            x0, y0, x1, y1 = _zoom_box(*sc.view_of)
            anchor = (int((anchor[0] - x0) * sc.view_of[0]), int((anchor[1] - y0) * sc.view_of[0]))
        ax, ay = max(6, min(236, anchor[0])), max(40, min(300, anchor[1]))
        off = (ax, ay) != tuple(anchor)  # the part is out of the picture: a plain name, no line to nowhere
        w = text_w(lab, 2)
        if look["lb"] == "banner":  # one plate above the subject, one under it
            y, half = (262, 68)[i], int((w / 2 + 14) * q)
            d.rectangle((127 - half, y - 6, 127 + half, y + 19), fill=INK)
            d.rectangle((127 - half, y - 6, 127 + half, y - 5), fill=accent)
            if q >= 1:
                text(d, 127 - w / 2, y, lab, WHITE, 2, None)
            continue
        if look["lb"] == "tag":
            x = max(12, min(230 - w, ax - w / 2))
            y = max(70, ay - 58) if i == 0 else min(262, ay + 34)
            if s["view"] == "molecule":  # the drawing fills the middle: name it above or below, not across
                y = (70, 262)[i]
        else:  # leader: at the side, joined to the part with a line
            x = 230 - w if ax > W // 2 else 12
            y = 76 if i == 0 else 258
        ex, ey = x + w / 2, y + (18 if ay > y else -3)
        if not off:
            d.line((ax, ay, ax + (ex - ax) * q, ay + (ey - ay) * q), fill=INK, width=4)
            d.line((ax, ay, ax + (ex - ax) * q, ay + (ey - ay) * q), fill=WHITE, width=2)
            d.ellipse((ax - 3, ay - 3, ax + 3, ay + 3), fill=WHITE, outline=INK)
        if q >= 1:
            d.rectangle((x - 5, y - 4, x + w + 5, y + 17), fill=INK)
            d.rectangle((x - 5, y - 4, x + w + 5, y - 3), fill=accent)
            text(d, x, y, lab, WHITE, 2, None)


# ------------------------------------------------------------------ changes of scene
TRANSITION = 10  # frames
_NOISE: dict = {}


def change(kind: str, a: Image.Image, b: Image.Image, q: float) -> Image.Image:
    """From picture a to picture b, q 0..1. Works at any size."""
    w, h = a.size
    e = ease(q)
    if e >= 1:
        return b
    if kind in ("push", "lift"):
        dx, dy = (int(w * (1 - e)), 0) if kind == "push" else (0, int(h * (1 - e)))
        page = Image.new("RGB", (w, h), INK)
        page.paste(a, (dx - w, 0) if kind == "push" else (0, dy - h))
        page.paste(b, (dx, dy))
        return page
    if kind == "door":
        half, shift = w // 2, int(w // 2 * e)
        page = b.copy()
        page.paste(a.crop((0, 0, half, h)), (-shift, 0))
        page.paste(a.crop((half, 0, w, h)), (half + shift, 0))
        return page
    if kind == "dissolve":
        if (w, h) not in _NOISE:
            small = (18, 32)
            noise = Image.frombytes("L", small, random.Random(7).randbytes(small[0] * small[1]))
            _NOISE[(w, h)] = noise.resize((w, h), Image.NEAREST)
        mask = _NOISE[(w, h)].point(lambda v: 255 if v < 256 * e else 0)
    else:
        mask = Image.new("L", (w, h), 0)
        d = ImageDraw.Draw(mask)
        if kind == "iris":
            r = e * (w * w + h * h) ** .5 * .6
            d.ellipse((w / 2 - r, h * .4 - r, w / 2 + r, h * .4 + r), fill=255)
        else:  # blinds
            step = h // 10
            for y in range(0, h, step):
                d.rectangle((0, y, w, y + int(step * e)), fill=255)
    return Image.composite(b, a, mask)


LOOP_FRAMES = 10  # the last third of a second turns into the first picture, so the restart is not visible


def close_loop(img, opening, scenes: list[dict], q: float, join, shown: list[tuple] | None = None):
    """The end of the video meets its beginning: a soft blend when the last scene shows the same thing as the
    first one, otherwise the normal change of scene."""
    a, b = scenes[0], scenes[-1]
    same = a["view"] == b["view"] and a.get("object", a.get("device")) == b.get("object", b.get("device"))
    if shown:  # the same subject composed differently is a different picture
        same = same and shown[0][1:] == shown[-1][1:]
    return Image.blend(img, opening, ease(q)) if same else join(img, opening, q)


def _zoom_box(z: float, cx: int = W // 2, cy: int = 190) -> tuple:
    w, h = W / z, H / z
    x, y = min(max(cx - w / 2, 0), W - w), min(max(cy - h / 2, 0), H - h)
    return x, y, x + w, y + h


def _zoom(img: Image.Image, z: float, cx: int = W // 2, cy: int = 190) -> Image.Image:
    return img.resize((W, H), Image.NEAREST, box=_zoom_box(z, cx, cy))


# ------------------------------------------------------------------ whole video
def frames(scenes: list[dict], starts: list[float], dur: float, seed: int = 0, loop: bool = True,
           design: dict | None = None):
    """Yield every frame as raw RGB bytes. One scene is kept in memory at a time. The art moves "on twos"
    (15 pictures a second, as pixel animation does); changes of scene use all 30."""
    look = design or DEFAULT_DESIGN
    border = _frame_of(look)
    shown = compositions(scenes, look)
    cur, sc, prev_last, held = -1, None, None, (None, b"")
    ends = starts[1:] + [dur]
    total, opening = int(dur * FPS), None
    for f in range(total):
        now = f / FPS
        i = max(j for j, s in enumerate(starts) if s <= now + 1e-6)
        if i != cur:
            if sc is not None:
                prev_last = _art(sc, now - starts[cur], scenes[cur], look, border)
            cur = i
            view, variant, repeat = shown[i]
            sc = variants(view)[variant](scenes[i], max(.5, ends[i] - starts[i]), seed * 31 + i * 7 + 1, look)
            sc.first, sc.repeat = i == 0, repeat
        t = now - starts[i]
        moving = bool(i) and t < TRANSITION / FPS and prev_last is not None
        closing = f - (total - LOOP_FRAMES) + 1 if loop else 0
        shake = type(sc) is scenes_device.Outside and scenes[i]["event"] in ("drop", "crack") and t < 1.0
        key = None if moving or closing > 0 or shake or not f else (i, int(t * FPS / 2))
        if key and held[0] == key:
            yield held[1]
            continue
        img = _art(sc, t, scenes[i], look, border)
        if moving:
            q = t * FPS / TRANSITION
            if scenes[i - 1]["view"] == "outside" and scenes[i]["view"] != "outside":  # dive into the device
                img = _zoom(prev_last, 1 + 7 * (q / .55) ** 2) if q < .55 else _zoom(img, 1.6 - .6 * (q - .55) / .45)
            else:
                img = change(look["tr"], prev_last, img, q)
        else:
            _overlay(img, sc, t)
        if shake:  # impact
            u = t - min(.62, sc.dur * .35)
            if 0 <= u < .28:
                a = int(7 * (1 - u / .28))
                moved = Image.new("RGB", (W, H), INK)
                moved.paste(img, (a * (1 if f % 2 else -1), a // 2 * (1 if f % 4 < 2 else -1)))
                img = moved
        if opening is None:
            opening = img.copy()
        if closing > 0:
            img = close_loop(img, opening, scenes, closing / LOOP_FRAMES, lambda a, b, q: change(look["tr"], a, b, q), shown)
        raw = img.tobytes()
        held = (key, raw)
        yield raw


def render(ffmpeg: str, scenes: list[dict], starts: list[float], dur: float, out: Path, threads: int = 2,
           seed: int = 0, on_progress=None, loop: bool = True, design: dict | None = None) -> Path:
    return encode(ffmpeg, frames(scenes, starts, dur, seed, loop, design), W, H,
                  f"scale={W * SCALE}:{H * SCALE}:flags=neighbor", dur, out, threads, on_progress)


def encode(ffmpeg: str, images, w: int, h: int, vf: str, dur: float, out: Path, threads: int = 2,
           on_progress=None) -> Path:
    """Pipe raw frames into a silent 1080x1920 video (the editor adds voice, captions and sound)."""
    cmd = [ffmpeg, "-hide_banner", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
           "-s", f"{w}x{h}", "-r", str(FPS), "-i", "-", "-vf", vf,
           "-c:v", "libx264", "-preset", "ultrafast", "-crf", "12", "-pix_fmt", "yuv420p", "-threads", str(threads), str(out)]
    flags = (0x08000000 | 0x00004000) if sys.platform == "win32" else 0
    errfile = out.with_suffix(".log")
    total = max(1, int(dur * FPS))
    with errfile.open("wb") as err:
        p = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=err, creationflags=flags)
        try:
            for i, raw in enumerate(images):
                p.stdin.write(raw)
                if on_progress and i % 60 == 0:
                    on_progress(int(100 * i / total))
            p.stdin.close()
        except (BrokenPipeError, OSError):
            pass  # ffmpeg died: its message is in the log file
        except BaseException:
            p.kill()
            p.wait()
            raise
        code = p.wait(timeout=600)
    msg = errfile.read_text(encoding="utf-8", errors="replace")[-400:]
    errfile.unlink(missing_ok=True)
    if code or not out.exists() or out.stat().st_size < 10_000:
        raise RuntimeError(f"Animation failed: {msg or code}")
    return out
