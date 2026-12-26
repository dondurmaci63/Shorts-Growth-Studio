"""2.0 trend search: which videos beat their OWN channel, not which channels are big.

Every scan
1. looks at a growing pool of channels in the niche (their latest uploads cost almost nothing to read),
2. uses a few searches a day only to find new channels for the pool,
3. ranks each video:  score = 100 x beat x timing x fit
     beat    views compared with what that channel normally has at the same age (10x or more = full marks)
     timing  how fast it is growing now and how fresh it is
     fit     how well the title matches our niche
A channel needs at least four older Shorts, otherwise "normal" means nothing and its videos are not ranked.
No AI is used for the ranking; the AI only sees the winners, and only when they really changed.
"""

from __future__ import annotations

import datetime as dt
import json
import logging
import math
import re
import statistics
import time

from . import languages, quota

log = logging.getLogger("shortsbot")

POOL_MAX = 60            # channels that are read in every scan
MIN_VIDEOS = 4           # older Shorts a channel needs for a fair "normal"
SHORT_MAX = 180          # seconds
WINDOW_H = 14 * 24       # videos older than this are not "now"
SEARCHES_PER_SCAN = 2
KEEP = 40

_STOP = set("""a an and are as at be but by can did do does for from get got has have how i if in into is it its just
like made make me more most my new no not of on one only or our out over really should so some than that the their them then there
these they this to too up use used using video videos vs was we were what when where which who why will with
don doesn didn isn aren wasn weren won couldn shouldn wouldn haven hasn makes making
without you your shorts short viral fyp trending part full best top
bir bu da de için ile mi ne nasıl neden ve ya çok daha en gibi her var yok şey""".split())
# too common in one niche to say what a video is about
GENERIC = set("""tech technology phone phones smartphone smartphones device devices app apps thing things people
year years day days time world secret secrets trick tricks tip tips fact facts know hidden actually never always
real truth slow slower slowing down stop stopped turn turning off setting settings fast faster save saving free unlock
teknoloji telefon telefonun cihaz uygulama gizli gerçek""".split())


# filler of titles: shared by two titles it says nothing about their subject
FILLER = set("""inside work works working secretly really without within way ways live lives living ate eat eats kill kills killed
could would every first last ever even still new old big small huge tiny strange weird crazy insane amazing surprising happen
happens happened cause causes change changes changed turn turns turned create creates created build builds built find finds found
hide hides hiding need needs keep keeps look looks see show shows start starts body human history science while during before
after against between behind under around near back away right wrong better worse truth lie lies myth popular ancient modern
simple easy hard long short high low hot cold million billion thousand second seconds minute minutes hour hours century
feel feels feeling overnight tonight today daily takes gets goes comes come tell tells happening
once twice again always almost never nobody everyone someone people man men woman women reason reasons explained story""".split())


def words(text: str) -> list[str]:
    """Meaningful words in order, lower case, without filler and hashtags signs."""
    out = []
    for w in re.findall(r"[^\W_]+(?:['’][^\W_]+)?", (text or "").lower().replace("wi-fi", "wifi")):
        w = re.sub(r"['’].*$", "", w)
        if len(w) > 1 and w not in _STOP and not w.isdigit():
            out.append(w)
    return out


def stem(w: str) -> str:
    return w if len(w) <= 4 else re.sub(r"(ing|ies|es|ed|s)$", "", w)[:7]


def subject(text: str) -> set[str]:
    return {stem(w) for w in words(text) if w not in GENERIC}


def fit(title: str, tags: str, ch: dict, own: set[str]) -> float:
    """0.2 to 1: how much of our niche's language the video uses."""
    niche = {stem(w) for w in words(" ".join([ch.get("niche", ""), " ".join(ch.get("trend_queries") or []),
                                             ch.get("description", "")]))} | own
    mine = {stem(w) for w in words(title)}
    more = {stem(w) for w in words((tags or "").replace(",", " "))}
    if not mine:
        return .2
    hits = len(mine & niche) + .5 * len((more - mine) & niche)
    return min(1.0, .3 + .35 * hits)


def expected(normal: float, age_h: float) -> float:
    """What this channel normally has at this age. Shorts collect most views in the first days, so a young
    video is compared with a part of the normal result (rises to all of it after three days)."""
    return max(1.0, normal * min(1.0, .15 + .85 * math.sqrt(max(0.0, age_h) / 72)))


def score(video: dict, normal: float | None, match: float) -> dict:
    """Adds 'multiple' and 'score' (0-100) to a video."""
    age, views = max(1.0, video["age_hours"]), video["views"]
    if not normal or views < 500 or age > WINDOW_H:
        return dict(video, multiple=None, score=0.0)
    multiple = views / expected(normal, age)
    beat = max(0.0, min(1.0, math.log10(max(multiple, .1)))) if multiple < 10 else 1.0
    speed = min(1.0, math.log10(1 + video["views_per_hour"]) / 4)     # 10,000 an hour = full
    fresh = .5 ** (age / 120)                                         # halves every five days
    return dict(video, multiple=round(multiple, 1), score=round(100 * beat * (.4 + .35 * speed + .25 * fresh) * match, 1))


def _age(iso: str, now: dt.datetime) -> float:
    try:
        return max(1.0, (now - dt.datetime.fromisoformat(iso.replace("Z", "+00:00"))).total_seconds() / 3600)
    except ValueError:
        return 1e6


def rank(channels: list[dict], ch: dict, own_topics: list[str] = (), now: dt.datetime | None = None) -> list[dict]:
    """channels: [{'title', 'id', 'videos': [{youtube_id,title,published_at,seconds,views,likes,comments,tags}]}]"""
    now = now or dt.datetime.now(dt.timezone.utc)
    own = set().union(*(subject(x) for x in own_topics)) if own_topics else set()
    rows = []
    for c in channels:
        shorts = [dict(v, age_hours=round(_age(v["published_at"], now), 1)) for v in c.get("videos") or []
                  if 0 < v.get("seconds", 0) <= SHORT_MAX]
        for v in shorts:
            others = [x["views"] for x in shorts if x["youtube_id"] != v["youtube_id"] and x["age_hours"] >= 72]
            normal = statistics.median(others) if len(others) >= MIN_VIDEOS else None
            v.update(channel=c["title"], channel_id=c["id"], normal=normal,
                     views_per_hour=round(v["views"] / max(1.0, v["age_hours"]), 1))
            row = score(v, normal, fit(v["title"], v.get("tags", ""), ch, own))
            if row["score"] >= 8 and row["multiple"] and row["multiple"] >= 1.5:
                rows.append(row)
    rows.sort(key=lambda r: -r["score"])
    seen: dict[str, int] = {}
    out = []
    for r in rows:  # one busy channel must not fill the list
        seen[r["channel_id"]] = seen.get(r["channel_id"], 0) + 1
        if seen[r["channel_id"]] <= 3:
            out.append(r)
    return out[:KEEP]


def themes(rows: list[dict], limit: int = 6) -> list[dict]:
    """Subjects that beat the normal on more than one channel (no AI)."""
    per: dict[str, dict] = {}
    for r in rows:
        ws = [w for w in words(r["title"]) if w not in GENERIC]
        for a, b in list(zip(ws, ws[1:])) + [(w, "") for w in ws if len(w) > 3]:
            key = f"{stem(a)} {stem(b)}".strip()
            x = per.setdefault(key, {"name": f"{a} {b}".strip(), "channels": set(), "score": 0.0, "titles": []})
            if r["channel_id"] not in x["channels"]:
                x["channels"].add(r["channel_id"])
                x["score"] += r["score"] * (1.6 if b else 1)
                x["titles"].append(r["title"])
    good = sorted((x for x in per.values() if len(x["channels"]) >= 2), key=lambda x: -x["score"])
    out: list[dict] = []
    for x in good:
        if not any(set(x["name"].split()) & set(y["theme"].split()) for y in out):
            out.append({"theme": x["name"], "channels": len(x["channels"]), "titles": x["titles"][:3]})
    return out[:limit]


def changed(rows: list[dict], before: list[str]) -> bool:
    """Is the top list different enough from the last analysed one to ask the AI again?"""
    top = [r["youtube_id"] for r in rows[:12]]
    return len(set(top) - set(before)) >= max(2, len(top) // 3)


# ------------------------------------------------------------------ scan
def scan(yt, ch: dict, d, quota_limit: int, on_progress=None) -> list[dict]:
    """Read the pool, add new channels, rank. Returns the ranked videos (also saved)."""
    now = time.time()
    say = on_progress or (lambda p: None)
    pool: dict[str, dict] = d.kv_get("trend_pool") or {}
    me = (d.kv_get("channel") or {}).get("id")
    lng = ch.get("content_language", "en")
    region = ch.get("region_code") or languages.lang(lng)["region"]
    market = f"{region}-{lng}"
    if d.kv_get("trend_market") != market:  # channels found for another country or language don't count here
        pool = {}

    # 1. a few searches (their own daily allowance: 100) find new channels, a different query each time
    queries = [q for q in ch.get("trend_queries") or [] if q.strip()] or [ch.get("niche", "")]
    count = max(SEARCHES_PER_SCAN, 4 if len(pool) < 15 else 0)
    turn = int(d.kv_get("trend_turn") or 0)
    found: set[str] = set()
    for i in range(min(count, len(queries))):
        if not quota.can_search():
            break
        q = queries[(turn + i) % len(queries)]
        try:
            found |= set(yt.search_channels(q, region, lng, ch.get("category_id", "")))
        except Exception as e:  # noqa: BLE001  one failed search must not stop the scan
            log.info("Trend search '%s' skipped: %s", q, e)
            if not pool:
                raise
        quota.spend(searches=1)
        say(10 + 6 * i)
    d.kv_set("trend_turn", turn + count)
    fresh = [c for c in found if c not in pool and c != me]
    if fresh:
        for c in yt.channels_by_id(fresh):
            pool[c["id"]] = _entry(c, now)
        quota.spend(units=(len(fresh) + 49) // 50)

    # 2. read the latest uploads of the pool
    order = sorted(pool.values(), key=lambda c: (-c.get("hits", 0), -c.get("added", 0)))[:POOL_MAX]
    if not quota.can_spend(int(len(order) * 1.6) + 5, quota_limit):
        order = order[:15]
    channels = []
    lists: list[tuple[dict, list[str]]] = []
    for i, c in enumerate(order):
        try:
            lists.append((c, yt.upload_ids(c["uploads"], 20)))
        except Exception as e:  # noqa: BLE001  closed or hidden channel
            log.info("Channel %s skipped: %s", c.get("title"), e)
            c["misses"] = c.get("misses", 0) + 1
        if i % 6 == 0:
            say(30 + int(40 * i / max(1, len(order))))
    quota.spend(units=len(order))
    ids = [v for _, x in lists for v in x]
    details = yt.videos_public(ids)
    quota.spend(units=(len(ids) + 49) // 50)
    cat = str(ch.get("category_id") or "")
    for c, x in lists:
        videos = [details[v] for v in x if v in details]
        shorts = [v for v in videos if 0 < v["seconds"] <= SHORT_MAX]
        c["shorts"], c["seen"] = len(shorts), now
        same = [v for v in shorts if not cat or v.get("category") == cat]
        # a channel of another category, or one that makes no Shorts, leaves the pool
        c["off"] = len(shorts) < MIN_VIDEOS or len(same) < len(shorts) / 3
        if not c["off"]:
            channels.append({"id": c["id"], "title": c["title"], "videos": videos})

    own = [r["title"] or "" for r in d.query("SELECT title FROM videos WHERE status='uploaded' ORDER BY id DESC LIMIT 25")]
    rows = rank(channels, ch, own)
    hit = {r["channel_id"] for r in rows}
    for c in order:  # channels that keep producing hits stay, quiet ones make room
        c["hits"] = round(.8 * c.get("hits", 0) + (1 if c["id"] in hit else 0), 2)
    pool = {k: c for k, c in pool.items() if not (c.get("off") or c.get("misses", 0) >= 3)}
    if len(pool) > POOL_MAX * 1.5:
        keep = sorted(pool.values(), key=lambda c: (-c.get("hits", 0), -c.get("added", 0)))
        pool = {c["id"]: c for c in keep[:POOL_MAX]}
    d.kv_set("trend_pool", pool)
    d.kv_set("trend_market", market)
    say(85)
    save(d, rows, now)
    log.info("Trends: %d channels read, %d new, %d videos above their channel's normal", len(channels), len(fresh), len(rows))
    return rows


def _entry(c: dict, now: float) -> dict:
    return {"id": c["id"], "title": c["title"], "uploads": c["uploads"], "subs": c.get("subscribers", 0),
            "added": now, "hits": 0}


def save(d, rows: list[dict], now: float) -> None:
    d.executemany(
        "INSERT INTO trends(youtube_id,scanned_at,title,channel,query,views,likes,comments,published_at,age_hours,"
        "views_per_hour,tags,channel_id,multiple,score,normal) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
        [(r["youtube_id"], now, r["title"], r["channel"], "", r["views"], r["likes"], r["comments"], r["published_at"],
          r["age_hours"], r["views_per_hour"], r.get("tags", ""), r["channel_id"], r["multiple"], r["score"],
          r["normal"]) for r in rows])
    d.execute("DELETE FROM trends WHERE scanned_at < ?", (now - 14 * 86400,))
    d.kv_set("trend_themes", {"at": now, "rows": themes(rows)})
    d.kv_set("last_trends", now)


# ------------------------------------------------------------------ repeated topics
def repeats(plan: dict, old: list[dict]) -> str | None:
    """The earlier video with the same subject, even when the words around it are different
    ("Virtual RAM is a lie" = "Why virtual RAM doesn't help")."""
    filler = {stem(w) for w in FILLER}

    def pairs(text):
        ws = [stem(w) for w in words(text) if w not in GENERIC]
        return {(a, b) for a, b in zip(ws, ws[1:]) if not (a in filler and b in filler)}  # not "happens to your body"
    new_pairs = pairs(plan.get("topic")) | pairs(plan.get("title"))
    def everything(text):  # common words count too: "3 phone settings to turn off" has no other ones
        return {stem(w) for w in words(text)}
    new = [subject(plan.get("topic")), subject(plan.get("title"))]
    new_all = [everything(plan.get("topic")), everything(plan.get("title"))]
    for r in old:
        name = r.get("title") or r.get("topic")
        for a in new_all:
            for b in (everything(r.get("topic")), everything(r.get("title"))):
                if len(a & b) >= 3 and len(a & b) / len(a | b) >= .55:
                    return name
        if new_pairs & (pairs(r.get("topic")) | pairs(r.get("title"))):
            return name
        for a in new:
            for b in (subject(r.get("topic")), subject(r.get("title"))):
                both = len(a & b)
                if both >= 2 and a & b - filler and both / min(len(a), len(b)) >= .6:
                    return name
    return None


def near(plan: dict, old: list[dict], niche: str = "") -> str | None:
    """An earlier video about the same main thing (one telling word is shared: "NFC", "stomach"). Not a
    repeat, but the next video should be about something else."""
    dull = {stem(w) for w in FILLER} | {stem(w) for w in words(niche)}
    mine = {w for w in subject(plan.get("title")) - dull if len(w) > 2}
    return next((r.get("title") or r.get("topic") for r in old if mine & subject(r.get("title"))), None)


def dumps(rows: list[dict]) -> str:
    return json.dumps(rows, ensure_ascii=False)
