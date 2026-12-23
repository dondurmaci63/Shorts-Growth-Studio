"""The topic of a new channel: the best one the owner's channels don't cover yet."""

from __future__ import annotations

from collections import Counter

from . import config, profile_art

# In the order they are given out: broad interest in the US, easy to show, and nothing where a mistake could harm
# somebody (no health, money or law). key: (English name, niche, trend searches, YouTube category)
TOPICS = {
    "tech": ("Technology", "how everyday technology works: phones, computers, AI, gadgets and the surprising stories "
             "behind them", ["how technology works", "tech facts", "smartphone tips", "ai explained"], "28"),
    "biology": ("Biology", "surprising biology: the human body, animals, cells and how life works",
                ["biology facts", "human body facts", "animal facts", "how the body works"], "27"),
    "chemistry": ("Chemistry", "chemistry in everyday life: elements, reactions and why materials behave the way they "
                  "do", ["chemistry facts", "chemistry experiments", "chemical reactions", "elements explained"], "27"),
    "history": ("History", "surprising true stories from history: ancient civilizations, inventions and forgotten "
                "events", ["history facts", "ancient history", "history stories", "forgotten history"], "27"),
    "space": ("Space", "space and the universe: planets, stars, black holes, rockets and life on a space station",
              ["space facts", "planets explained", "black holes", "astronaut life in space"], "28"),
    "psychology": ("Psychology", "everyday psychology: why we think, remember, choose and get fooled the way we do",
                   ["psychology facts", "how the brain works", "optical illusions explained", "memory tricks"], "27"),
    "geography": ("Geography", "surprising geography: countries, borders, maps, extreme places and why they are the "
                  "way they are", ["geography facts", "map facts", "country facts", "strange borders"], "27"),
    "ocean": ("Ocean", "the ocean and the deep sea: whales, sharks, strange creatures, waves and unexplored places",
              ["ocean facts", "deep sea creatures", "shark facts", "whale facts"], "27"),
    "engineering": ("Engineering", "engineering: how bridges, skyscrapers, tunnels, engines and giant machines are built",
                    ["engineering facts", "how bridges are built", "how engines work", "mega projects"], "28"),
    "mythology": ("Mythology", "mythology: Greek, Norse and Egyptian gods, heroes, monsters and what the legends mean",
                  ["greek mythology", "norse mythology", "egyptian gods", "mythical creatures"], "27"),
    "physics": ("Physics", "physics in everyday life: gravity, light, sound, motion and experiments that look impossible",
                ["physics facts", "physics experiments", "gravity explained", "how light works"], "28"),
    "food": ("Food", "the science of food: why popular foods taste, smell, cook and melt the way they do, and where "
             "they come from", ["food facts", "food science", "how food is made", "origin of foods"], "27"),
    "language": ("Words", "the English language: where words and idioms come from and why we say things the way we do",
                 ["word origins", "english idioms", "language facts", "etymology"], "27"),
    "math": ("Math", "math made fun: number tricks, puzzles, probability and patterns that seem impossible",
             ["math tricks", "math puzzles", "math facts", "probability explained"], "27"),
}
_AUTOMATIC = {t[1] for t in TOPICS.values()} | {config.CHANNEL_DEFAULTS["niche"]}


def of(ch: dict) -> str:
    return profile_art.subject(ch, ch.get("youtube_title") or "")


def following(channels: list[dict]) -> str:
    """The first topic no channel has; when all are taken, the one the fewest channels have."""
    used = Counter(of(ch) for ch in channels)
    return min(TOPICS, key=lambda k: used[k])


def suggested_name(channels: list[dict]) -> str:
    """'Konserve Space' when the owner's channels share their first word, else 'Space Explained'."""
    label = TOPICS[following(channels)][0]
    first = Counter(names[0] for ch in channels if len(names := (ch.get("youtube_title") or ch["name"]).split()) > 1)
    brand, n = first.most_common(1)[0] if first else ("", 0)
    return f"{brand} {label}" if n > 1 else f"{label} Explained"


def give(ch: dict, key: str) -> None:
    _name, niche, queries, category = TOPICS[key]
    ch.update(niche=niche, trend_queries=list(queries), category_id=category)


def assign(ch: dict, others: list[dict]) -> str:
    """Give a new channel its topic: the one in its name, else the next free one. Returns the topic's key."""
    key = profile_art.subject({"name": ch["name"]})
    if key not in TOPICS:
        key = following(others)
    give(ch, key)
    return key


def is_automatic(ch: dict) -> bool:
    return ch.get("niche") in _AUTOMATIC


def follow_title(ch: dict) -> bool:
    """The connected YouTube channel is about something else than the topic the app gave: the YouTube name wins."""
    key = profile_art.subject({"name": ch.get("youtube_title") or ""})
    if key not in TOPICS or not is_automatic(ch) or ch["niche"] == TOPICS[key][1]:
        return False
    give(ch, key)
    ch["name"] = ch["youtube_title"][:60]
    return True


def changed_by_owner(ch: dict) -> None:
    """After the owner typed another topic: the trend searches must not stay on the old one."""
    known = profile_art.subject({"niche": ch["niche"]})
    ch["trend_queries"] = list(TOPICS[known][2]) if known in TOPICS else []
