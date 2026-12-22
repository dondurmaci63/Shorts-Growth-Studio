"""Hook scoring: the AI writes five openings, this picks the strongest one (no AI call).

Five properties, 0-100 each; the result is 60 % the mean and 40 % the weakest one, because a hook with
one dead property loses viewers there. A low score is a reason to look again; a high score is no promise.
The word lists follow the hook scorer of the yt-script skill (tested there on real short-form hooks).
"""

from __future__ import annotations

import re

_FILLER = set("basically actually literally just really very so kind sort like guys hey welcome today video "
              "subscribe channel merhaba arkadaşlar bugün aslında gerçekten çok yani şey video kanal".split())
_VAGUE = set("amazing incredible insane crazy huge massive changer secret powerful ultimate best revolutionary "
             "blowing unbelievable inanılmaz muhteşem harika müthiş çılgın efsane".split())
_NUMBER = re.compile(r"\d")
_YOU = re.compile(r"\b(you|your|you're|yourself|sen|senin|sana|seni|siz|sizin|telefonun|bilgisayarın)\b", re.I)
_STAKE = re.compile(r"\b(lose|lost|losing|wast\w*|quit|fail\w*|broke\w*|break\w*|cost\w*|risk\w*|before|stop\w*|never|die[sd]?|dying|"
                    r"dead|kill\w*|ruin\w*|destroy\w*|steal\w*|kayb\w*|boz\w*|öl\w*|sakın|asla|risk\w*|dur\w*|çal\w*)\b", re.I)
_GAP = re.compile(r"\b(why|how|what|which|until|but|nobody|almost|except|reason|until|wrong|neden|nasıl|hangi|ama|kimse|"
                  r"neredeyse|yanlış|sebep)\b", re.I)
_CLOSED = re.compile(r"\b(because|so that|which means|çünkü|yani)\b", re.I)


def parts(text: str) -> dict[str, int]:
    ws = re.findall(r"[^\W_][\w'’%$.]*", (text or "").lower())
    if not ws:
        return dict.fromkeys(("specific", "you", "stakes", "curiosity", "length"), 0)

    def cap(v):
        return int(max(0, min(100, v)))
    names = sum(1 for x in text.split()[1:] if x[:1].isupper())
    n = len(ws)
    return {
        "specific": cap(38 + 22 * len(_NUMBER.findall(text)[:2]) + min(24, 8 * names)
                        - 16 * sum(w in _VAGUE for w in ws) - 5 * sum(w in _FILLER for w in ws)),
        "you": cap(30 + 20 * len(_YOU.findall(text)) + (30 if _YOU.search(" ".join(text.split()[:6])) else 0)),
        "stakes": cap(26 + 28 * len(_STAKE.findall(text)) + (12 if _NUMBER.search(text) else 0)),
        "curiosity": cap(28 + 18 * len(_GAP.findall(text)) + (18 if text.strip().endswith("?") else 0)
                         - (18 if _CLOSED.search(text) else 0)),
        # it has to be said in about two to three seconds
        "length": 100 if 6 <= n <= 12 else cap(100 - 12 * (6 - n)) if n < 6 else cap(100 - 9 * (n - 12)),
    }


def score(text: str) -> int:
    v = list(parts(text).values())
    return round(.6 * sum(v) / len(v) + .4 * min(v))


def best(options: list[str], recent: list[str] = ()) -> tuple[str, int]:
    """The strongest opening that does not start like one of the last videos."""
    def start(x):
        return " ".join(re.findall(r"\w+", (x or "").lower())[:2])
    used = {start(x) for x in recent}
    clean = [x.strip() for x in options if isinstance(x, str) and 3 <= len(x.split()) <= 22]
    ranked = sorted(((score(x) - (15 if start(x) in used else 0), -i, x) for i, x in enumerate(clean)), reverse=True)
    return (ranked[0][2], ranked[0][0]) if ranked else ("", 0)


def swap(script: str, hook: str) -> str:
    """Put the chosen opening in place of the script's first sentence."""
    script, hook = (script or "").strip(), (hook or "").strip()
    if not hook or not script:
        return script
    if hook[-1] not in ".!?…":
        hook += "."
    m = re.match(r"^.+?[.!?…]+(?=\s|$)", script, re.S)
    rest = script[m.end():].strip() if m else ""
    return f"{hook} {rest}" if rest else script
