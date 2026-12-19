"""Profanity filter for scripts, titles, descriptions and comment replies.

A small word list per language plus a few word stems. It is a last safety net:
the AI is also told to keep everything clean and advertiser-friendly.
"""
from __future__ import annotations

import re

# Whole words, lower case. "*" at the end means "any ending" (a word stem).
_WORDS = """
fuck* motherfuck* shit shitty bullshit bitch* bastard* asshole* dick dickhead cunt* whore* slut* wank*
retard* nigger* nigga* fag faggot* twat* prick
amk aq orospu* piç piçler siktir* sikerim sikeyim sikik yarrak* götveren ibne* kahpe* amına amcık* pezevenk*
şerefsiz* gavat* puşt* yavşak* oç
scheiße scheisse arschloch* fotze* wichser* hurensohn* schlampe* ficken fick
mierda puta puto putas joder coño cabrón cabron pendejo* gilipollas verga chingar* chingada culero*
merde putain connard* salope* enculé* pute nique*
porra caralho* foda-se buceta* cacete viado
cazzo* stronzo* puttana* vaffanculo minchia troia
блять бля сука* хуй* пизд* ебать ебан* мудак* нахуй
anjing bangsat kontol memek ngentot bajingan
"""


def _compile() -> re.Pattern:
    parts = []
    for w in _WORDS.split():
        stem = w.endswith("*")
        w = re.escape(w.rstrip("*"))
        parts.append(w + (r"\w*" if stem else ""))
    # (?<!\w) / (?!\w) instead of \b so that words with ş, ü, ñ, Cyrillic... work too.
    return re.compile(r"(?<!\w)(?:" + "|".join(parts) + r")(?!\w)", re.IGNORECASE | re.UNICODE)


_PATTERN = _compile()


def find(text: str) -> list[str]:
    """Swear words found in the text (empty list = clean)."""
    return sorted({m.group(0).lower() for m in _PATTERN.finditer(text or "")})


def is_clean(*texts: str) -> bool:
    return not any(find(t) for t in texts)


def mask(text: str) -> str:
    """Replace swear words with their first letter + ***."""
    return _PATTERN.sub(lambda m: m.group(0)[0] + "***", text or "")


def remove(text: str) -> str:
    """Drop swear words entirely (for text that will be spoken)."""
    out = _PATTERN.sub("", text or "")
    out = re.sub(r"\s+([,.!?])", r"\1", out)
    out = re.sub(r",+([.!?])", r"\1", out)
    return re.sub(r"[ \t]{2,}", " ", out).strip()
