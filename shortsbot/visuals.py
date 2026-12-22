"""2.0: decides how a video is shown and draws it. Styles: pixel, vector, paper (all drawn on this PC,
free) and stock (real footage). The AI picks the style that explains the topic best; the owner can limit the
choice or fix one style in Settings."""

from __future__ import annotations

import logging
import re
import zlib
from pathlib import Path

from . import brand, edit, motion, pixel, style

log = logging.getLogger("shortsbot")

STYLES = ("pixel", "vector", "paper", "stock")
DRAWN = ("pixel", "vector", "paper")

SCENES_SCHEMA = {
    "type": "array",
    "items": {
        "type": "object",
        "properties": {
            "view": {"type": "string", "enum": list(pixel.VIEWS) + [v for v in motion.VIEWS if v not in pixel.VIEWS]},
            "object": {"type": "string"},
            "object2": {"type": "string"},
            "event": {"type": "string", "enum": list(pixel.EVENTS)},
            "label": {"type": "string"}, "label2": {"type": "string"},
            "time": {"type": "string"}, "value": {"type": "string"},
        },
        "required": ["view", "object", "object2", "event", "label", "label2", "time", "value"],
        "additionalProperties": False,
    },
}

_RULES = (  # used when the AI's choice is missing: the words of the topic decide
    ("stock", r"\bnews\b|breaking|announced|lawsuit|earthquake|election|recall"),
    ("paper", r"rocket|spacex|space|satellite|\bcar\b|tesla|robot|drone|plane|factory|history|invent(?:ed|or|ion)|founder|first ever|in (?:18|19)\d\d|story|once|how .* started|bankrupt|forgotten"),
    ("pixel", r"inside|battery|chip|\bram\b|gpu|cpu|processor|screen|pixel|overheat|charg|gaming|game|console|storage|antenna|water|usb|cable"),
    (r"\bcar\b|tesla|rocket|spacex|space|satellite|robot|drone|foldable|headset|size|design|machine|plane|factory"),
    ("vector", r"\bapp\b|setting|trick|\btip|\bai\b|chatgpt|google|internet|privacy|password|money|hack|scam|whatsapp|wi-?fi"),
)


def allowed(ch: dict) -> list[str]:
    fixed = ch.get("visual_style", "auto")
    if fixed in STYLES:
        return [fixed]
    return [s for s in ch.get("visual_styles") or STYLES if s in STYLES] or list(STYLES)


def guess(text: str, options: list[str]) -> str:
    s = (text or "").lower()
    points = {k: len(re.findall(rx, s)) for k, rx in _RULES if k in options}
    best = max(points, key=points.get, default=options[0])
    return best if points.get(best) else next((x for x in ("vector", "pixel", "paper", "stock") if x in options), options[0])


def prompt(ch: dict, recent: list[str], results: str = "") -> str:
    """The part of the planning prompt that asks for the look and the scenes."""
    options = allowed(ch)
    text = motion.STYLE_GUIDE + f"  Allowed styles: {', '.join(options)}.\n"
    if recent and len(options) > 1:
        text += f"  Our last videos used: {', '.join(recent)}. If two styles fit equally well, take the one used less.\n"
    if results:
        text += f"  Average views of our own videos by style: {results}.\n"
    if "pixel" in options:
        text += "- scenes when visual_style is pixel (object = the device; object2 = same as object):\n" + pixel.PROMPT.replace(
            "- scenes: ", "  ").replace("device", "object")
    if any(s in options for s in ("vector", "paper")):
        text += motion.prompt_rules()
    text += ("- scenes when visual_style is stock: still fill them as for vector; they are drawn if no fitting footage"
             " is found.\n")
    return text


def settle(ch: dict, plan: dict) -> str:
    """Fix the style of a plan (the AI's choice when allowed) and store it in the plan."""
    options = allowed(ch)
    want = plan.get("visual_style")
    if want not in options:
        want = guess(f"{plan.get('topic', '')} {plan.get('title', '')} {plan.get('script', '')}", options)
    plan["visual_style"] = want
    return want


def draw(cfg: dict, ch: dict, plan: dict, narration: Path, srt: str, out: Path, on_progress=None,
         look: str | None = None) -> list[dict]:
    """Draw the silent animation for a finished voice-over. Returns the scenes that were used."""
    ffmpeg = brand.find_ffmpeg(cfg)
    if not ffmpeg:
        raise RuntimeError("ffmpeg not found")
    look = look or plan["visual_style"]
    cues, loop = edit.parse_srt(srt), bool(ch.get("loop_end", True))
    dur = edit.length(edit.duration(ffmpeg, narration), cues, loop)
    if dur < 3 or not cues:
        raise RuntimeError("no voice timings for the animation")
    sentences = pixel.split_sentences(plan["script"])
    starts = pixel.cut_points(cues, sentences, dur)
    topic, planned = f"{plan.get('topic', '')} {plan.get('title', '')}", plan.get("scenes") or []
    threads = max(1, min(16, int(cfg.get("moneyprinter", {}).get("threads", 2) or 2)))
    seed = zlib.crc32(topic.encode()) % 1000
    if look == "pixel":
        planned = [dict(x, device=x.get("object")) for x in planned if isinstance(x, dict)]
        scenes = pixel.scenes_for(sentences, planned, topic)
        scenes, starts = _pace(scenes, starts, dur)
        plan["_sounds"] = scene_sounds(look, scenes, starts, dur)
        pixel.render(ffmpeg, scenes, starts, dur, out, threads, seed, on_progress, loop)
    else:
        scenes = motion.clean_scenes(sentences, planned, topic)
        scenes, starts = _pace(scenes, starts, dur)
        plan["_sounds"] = scene_sounds(look, scenes, starts, dur)
        font = edit.font_choice(cfg, ch, style.resolve(ch))[0]
        motion.render(ffmpeg, look, scenes, starts, dur, out, threads, seed, str(font) if font else None, on_progress,
                      loop)
    plan["_drawn"] = look
    return scenes


_SOUND = {"drop": "hit", "crack": "hit", "water": "splash", "heat": "heat", "cold": "cold", "charge": "charge", "tap": "tap",
          "signal": "signal", "hack": "hack", "slow": "slow", "off": "slow", "fast": "cut", "grow": "grow", "vibrate": "signal",
          "scan": "scan", "block": "block", "idle": "pop", "flow": "pop"}
SOUNDS = Path(__file__).with_name("sfx")


def scene_sounds(look: str, scenes: list[dict], starts: list[float], dur: float) -> list[dict]:
    """One sound on the frame where each scene's action happens, and a soft one on the cut."""
    def pick(kind):
        own = SOUNDS / f"px_{kind}.mp3"
        return str(own if look == "pixel" and own.exists() else SOUNDS / f"{kind}.mp3")
    out, last = [], ""
    for i, (s, t) in enumerate(zip(scenes, starts)):
        if i:  # the loudest point of the swoosh sits on the cut
            out.append({"t": max(0.0, t - .06), "file": pick("page" if look == "paper" else "cut"), "vol": .3})
        kind = "time" if s.get("time") and i else _SOUND.get(s["event"], "pop")
        if kind == last:  # the same sound twice in a row gets tiring
            continue
        last = kind
        at = t + {"hit": .42, "splash": .5, "block": .4, "time": 0.0}.get(kind, .3)
        if at < dur - .5:
            out.append({"t": round(at, 2), "file": pick(kind), "vol": .3 if kind in ("time", "hack", "heat") else .42})
    return [s for s in out if Path(s["file"]).exists()]


def _pace(scenes: list[dict], starts: list[float], dur: float, longest: float = 4.5, shortest: float = 1.0):
    """Keep the picture changing: very short shots join their neighbour, long ones get a second shot."""
    out, at = [], []
    for i, (s, t) in enumerate(zip(scenes, starts)):
        end = starts[i + 1] if i + 1 < len(starts) else dur
        if out and end - t < shortest:
            continue
        out.append(s)
        at.append(t)
        if end - t > longest and i + 1 < len(scenes):  # look ahead at the next subject, then return
            s2 = dict(s, label="", label2="", time="")
            if "device" in s:
                s2["view"] = {"board": "network", "outside": "board"}.get(s["view"], "outside")
            else:
                s2["view"] = {"hero": "inside", "inside": "hero", "flow": "hero"}.get(s["view"], "hero")
            out.append(s2)
            at.append(t + (end - t) / 2)
    return out, at
