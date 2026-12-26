"""2.0: decides how a video is shown and draws it. Styles: pixel, vector, paper (all drawn on this PC,
free) and stock (real footage). The AI picks the style that explains the topic best; the owner can limit the
choice or fix one style in Settings."""

from __future__ import annotations

import logging
import re
import zlib
from pathlib import Path

from . import drawproc, edit, motion, pixel, style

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
    ("pixel", r"\bcells?\b|blood|\bdna\b|heart|brain|bacteri|virus|\batoms?\b|molecul|reaction|crystal|castle|empire|pyramid|"
              r"inside|battery|chip|\bram\b|gpu|cpu|processor|screen|pixel|overheat|charg|gaming|game|console|storage|antenna|water|usb|cable"),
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
    if "stock" in options and len(options) > 1:
        text += ("  Not every video has to be animated: real footage (stock) is right for people, places, everyday scenes and"
                 " products a camera can film; animate what a camera cannot show.\n")
        if len(recent) >= 3 and "stock" not in recent[:3]:
            text += "  The last three were all animated: choose stock now unless this subject cannot be filmed.\n"
    if results:
        text += f"  Average views of our own videos by style: {results}.\n"
    if "pixel" in options:
        text += "- scenes when visual_style is pixel (object2 = same as object):\n" + pixel.PROMPT.replace("- scenes: ", "  ")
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
    if want in DRAWN:
        fits = {want: fit(ch, plan, want)}
        if fits[want] < MIN_FIT:  # another drawing style may know the things this video is about
            fits.update((x, fit(ch, plan, x)) for x in DRAWN if x in options and x != want)
            best = max(fits, key=fits.get)
            log.info("%s drawings would match %d%% of the sentences, %s %d%%", want, fits[want] * 100, best, fits[best] * 100)
            want = "stock" if fits[best] < MIN_FIT and "stock" in options else best
        plan["_fit"] = round(max(fits.values()), 2)
    plan["visual_style"] = want
    return want


MIN_FIT = .65


def scenes_of(ch: dict, plan: dict, look: str, sentences: list[str]) -> list[dict]:
    topic, planned = f"{plan.get('topic', '')} {plan.get('title', '')}", plan.get("scenes") or []
    # an AI that ignores the asked form may send a list where a word belongs
    planned = [{k: v if isinstance(v, (str, int, float)) else "" for k, v in x.items()} for x in planned if isinstance(x, dict)]
    if look != "pixel":
        return motion.clean_scenes(sentences, planned, topic)
    planned = [dict(x, device=x.get("object")) for x in planned]
    return pixel.scenes_for(sentences, planned, topic, pixel.theme_of(f"{topic} {plan.get('script', '')}", ch))


def fit(ch: dict, plan: dict, look: str | None = None) -> float:
    """0..1: the share of sentences whose picture is what the AI asked for or what the sentence names."""
    sentences = pixel.split_sentences(plan.get("script") or "")
    if not sentences:
        return 1.0
    scenes = scenes_of(ch, plan, look or plan.get("visual_style") or "vector", sentences)
    return sum(bool(s.get("fit")) for s in scenes) / len(scenes)


def draw(cfg: dict, ch: dict, plan: dict, narration: Path, srt: str, out: Path, on_progress=None,
         look: str | None = None, recent: list[str] | None = None) -> list[dict]:
    """Draw the silent animation for a finished voice-over. Returns the scenes that were used.

    recent: look signatures of the channel's last videos, newest last; this video avoids them. Its own
    signature is left in plan["_look"]."""
    ffmpeg = edit.find_ffmpeg(cfg)
    if not ffmpeg:
        raise RuntimeError("ffmpeg not found")
    look = look or plan["visual_style"]
    cues, loop = edit.parse_srt(srt), bool(ch.get("loop_end", True))
    dur = edit.length(edit.duration(ffmpeg, narration), cues, loop)
    if dur < 3 or not cues:
        raise RuntimeError("no voice timings for the animation")
    sentences = pixel.split_sentences(plan["script"])
    starts = pixel.cut_points(cues, sentences, dur)
    topic = f"{plan.get('topic', '')} {plan.get('title', '')}"
    threads = max(1, min(16, int(cfg.get("moneyprinter", {}).get("threads", 2) or 2)))
    seed = zlib.crc32(topic.encode()) % 1000
    theme = pixel.theme_of(f"{topic} {plan['script']}", ch)
    design = pixel.design(theme, seed, recent)
    scenes = scenes_of(ch, plan, look, sentences)
    font = None if look == "pixel" else edit.font_choice(cfg, ch, style.resolve(ch))[0]
    scenes, starts = _pace(scenes, starts, dur)
    plan["_sounds"] = scene_sounds(look, scenes, starts, dur)
    drawproc.render({"ffmpeg": ffmpeg, "look": look, "scenes": scenes, "starts": starts, "dur": dur, "out": str(out),
                     "threads": threads, "seed": seed, "font": str(font) if font else None, "loop": loop,
                     "design": design}, on_progress)
    plan["_drawn"] = look
    plan["_look"] = pixel.signature(design, scenes if look == "pixel" else None)
    return scenes


# Only things that make a sound in real life get one (2.0.1): it helps to understand the picture, not to decorate it.
_SOUND = {"drop": "hit", "crack": "hit", "water": "splash", "heat": "heat", "charge": "charge", "tap": "tap",
          "vibrate": "signal", "scan": "scan", "block": "block"}
SOUND_GAP = 5.0  # seconds between two sounds
SOUNDS = Path(__file__).with_name("sfx")


def scene_sounds(look: str, scenes: list[dict], starts: list[float], dur: float) -> list[dict]:
    """A sound on the frame where something audible happens; most scenes stay silent under the voice."""
    def pick(kind):
        own = SOUNDS / f"px_{kind}.mp3"
        return str(own if look == "pixel" and own.exists() else SOUNDS / f"{kind}.mp3")
    out, last, before = [], "", -SOUND_GAP
    for i, (s, t) in enumerate(zip(scenes, starts)):
        kind = _SOUND.get(s["event"])
        at = t + {"hit": .42, "splash": .5, "block": .4}.get(kind, .3)
        if not kind or kind == last or at - before < SOUND_GAP or at > dur - .5:
            continue
        last, before = kind, at
        out.append({"t": round(at, 2), "file": pick(kind)})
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
            if "device" not in s:  # pixel scenes keep the subject: a returning view is composed differently
                s2["view"] = {"hero": "inside", "inside": "hero", "flow": "hero"}.get(s["view"], "hero")
            out.append(s2)
            at.append(t + (end - t) / 2)
    return out, at
