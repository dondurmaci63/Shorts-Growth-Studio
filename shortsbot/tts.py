"""2.0: the narrator. Free: the engine's built-in voices. Best: ElevenLabs with the owner's own key.

The ElevenLabs answer brings the time of every letter, so captions and drawings follow the speech exactly.
If it fails (no credit, no internet) the video is made with the free voice instead of being lost.
"""

from __future__ import annotations

import base64
import logging
import time
from pathlib import Path

import requests

from . import edit, errors, languages

log = logging.getLogger("shortsbot")
API = "https://api.elevenlabs.io/v1"
MODEL = "eleven_multilingual_v2"
KEY_URL = "https://elevenlabs.io/app/settings/api-keys"


class VoiceBusy(RuntimeError):
    """The voice service does not answer right now: the job is tried again later."""


def with_voice(ch: dict, fn, wait: float = 12):
    """Run fn(channel) with the channel's voice. The free voice service sometimes refuses a voice for a while:
    try again, then try another voice of the same language and gender, then give up for now."""
    first = languages.channel_voice(ch)
    others = [v for v in languages.voices_for(ch.get("content_language", "en"), ch.get("voice_gender")) if v != first]
    for i, voice in enumerate([first, first, *others[:1]]):
        try:
            return fn(dict(ch, voice_name=voice))
        except RuntimeError as e:
            if not any(x in str(e) for x in ("synthesize audio", "at audio", "Voice-over", "Voice preview")):
                raise
            log.warning("The voice %s did not answer (%d): %s", voice, i + 1, str(e)[:160])
            last = e
            if i == 0:
                time.sleep(wait)
    raise VoiceBusy("The voice service does not answer right now") from last


def _key(cfg: dict) -> str:
    return (cfg.get("media", {}).get("elevenlabs_api_key") or "").strip()


def best(cfg: dict, ch: dict) -> bool:
    return ch.get("voice_engine") == "elevenlabs" and bool(_key(cfg))


def _check(r) -> None:
    if r.status_code in (401, 403):
        raise RuntimeError("ElevenLabs refused the key (check the key and its permissions)")
    if r.status_code >= 400:
        raise RuntimeError(f"ElevenLabs {r.status_code}: {r.text[:200]}")


def voices(cfg: dict) -> list[dict]:
    r = requests.get(f"{API}/voices", headers={"xi-api-key": _key(cfg)}, timeout=30)
    _check(r)
    return [{"id": v["voice_id"], "name": v.get("name") or v["voice_id"],
             "gender": (v.get("labels") or {}).get("gender", "")} for v in r.json().get("voices", [])]


def to_srt(alignment: dict, words_per_cue: int = 5) -> str:
    """Letter times -> short captions that break at punctuation."""
    words, cur, start, end = [], "", 0.0, 0.0
    for c, a, b in zip(alignment["characters"], alignment["character_start_times_seconds"],
                       alignment["character_end_times_seconds"]):
        if c.isspace():
            if cur:
                words.append((cur, start, end))
            cur = ""
            continue
        if not cur:
            start = a
        cur, end = cur + c, b
    if cur:
        words.append((cur, start, end))
    out, group = [], []
    for i, w in enumerate(words):
        group.append(w)
        if len(group) >= words_per_cue or w[0][-1] in ".!?,;:…" or i == len(words) - 1:
            out.append(f"{len(out) + 1}\n{_stamp(group[0][1])} --> {_stamp(group[-1][2])}\n"
                       + " ".join(x[0] for x in group) + "\n")
            group = []
    return "\n".join(out)


def _stamp(t: float) -> str:
    ms = max(0, round(t * 1000))
    return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"


def speak(cfg: dict, ch: dict, text: str, dest: Path) -> str:
    """ElevenLabs voice into `dest` (mp3); returns the captions."""
    voice = (ch.get("eleven_voice") or "").strip()
    if not voice:
        known = voices(cfg)
        want = ch.get("voice_gender", "male")
        voice = next((v["id"] for v in known if v["gender"] == want), known[0]["id"] if known else "")
        if not voice:
            raise RuntimeError("ElevenLabs has no voice in this account")
        ch["eleven_voice"] = voice  # the channel keeps one host
    r = requests.post(f"{API}/text-to-speech/{voice}/with-timestamps", timeout=180,
                      headers={"xi-api-key": _key(cfg)}, params={"output_format": "mp3_44100_128"},
                      json={"text": text, "model_id": MODEL,
                            "voice_settings": {"stability": 0.45, "similarity_boost": 0.75,
                                               "speed": min(1.2, max(0.8, languages.channel_rate(ch)))}})
    _check(r)
    data = r.json()
    if not data.get("alignment"):
        raise RuntimeError("ElevenLabs sent no word timings")
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_bytes(base64.b64decode(data["audio_base64"]))
    return to_srt(data["alignment"])


def narration(cfg: dict, mpt, ch: dict, script: str, dest_dir: Path) -> tuple[Path, str]:
    if best(cfg, ch):
        try:
            audio = dest_dir / "narration.mp3"
            srt = speak(cfg, ch, script, audio)
            if edit.parse_srt(srt):
                return audio, srt
        except Exception as e:  # noqa: BLE001 - the free voice always works
            log.warning("ElevenLabs voice failed, using the free voice: %s", str(e)[:200])
            errors.record("voice", e)
    return with_voice(ch, lambda c: mpt.narration(c, script, dest_dir))


def preview(cfg: dict, mpt, ch: dict, text: str, dest: Path) -> Path:
    if best(cfg, ch):
        speak(cfg, ch, text, dest)
        return dest
    mpt.ensure_up()
    return with_voice(ch, lambda c: mpt.preview_voice(c, text, dest), wait=2)
