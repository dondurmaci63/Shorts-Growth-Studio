"""News follow-up: free RSS feeds -> same story from several sources -> a video in our own words.

- Feeds: Google News RSS searches for the channel's keywords (free, no key) plus the owner's own feeds.
- Reliability: a built-in score per news domain (wire services and big newsrooms high, unknown
  sites low). A story is only used when at least 2 different sites report it.
- The script is written in our own words (copy check against the headlines), every video carries
  the sources and the date, and news videos always wait for the owner's approval.
"""

from __future__ import annotations

import datetime as dt
import email.utils
import hashlib
import html
import logging
import re
import time
import urllib.parse
import xml.etree.ElementTree as ET

import requests

from . import originality

log = logging.getLogger("shortsbot")

TRUST = {  # 0..1, unknown domains get 0.4
    "reuters.com": 0.95, "apnews.com": 0.95, "bbc.com": 0.9, "bbc.co.uk": 0.9, "afp.com": 0.92,
    "nytimes.com": 0.85, "washingtonpost.com": 0.85, "wsj.com": 0.85, "ft.com": 0.85, "bloomberg.com": 0.85,
    "theguardian.com": 0.82, "npr.org": 0.85, "cnbc.com": 0.8, "cnn.com": 0.75, "nbcnews.com": 0.78,
    "abcnews.go.com": 0.78, "cbsnews.com": 0.78, "axios.com": 0.8, "theverge.com": 0.78, "wired.com": 0.78,
    "arstechnica.com": 0.8, "techcrunch.com": 0.75, "engadget.com": 0.72, "nature.com": 0.92,
    "science.org": 0.92, "nasa.gov": 0.95, "who.int": 0.92, "dw.com": 0.85, "aljazeera.com": 0.75,
    "aa.com.tr": 0.75, "trthaber.com": 0.7, "bbc.com/turkce": 0.88, "ntv.com.tr": 0.7, "hurriyet.com.tr": 0.65,
    "elpais.com": 0.82, "lemonde.fr": 0.85, "spiegel.de": 0.85, "zeit.de": 0.83,
}
LOW = ("blogspot.", "wordpress.", "medium.com", "substack.com", "youtube.com", "tiktok.com", "facebook.com",
       "x.com", "twitter.com", "reddit.com")
UA = {"User-Agent": "Mozilla/5.0 (ShortsGrowthStudio news reader)"}


def domain(url: str) -> str:
    host = urllib.parse.urlparse(url or "").netloc.lower()
    return host[4:] if host.startswith("www.") else host


def trust(dom: str) -> float:
    if any(x in dom for x in LOW):
        return 0.15
    for k, v in TRUST.items():
        if dom == k or dom.endswith("." + k):
            return v
    return 0.4


def google_news_url(query: str, lang: str = "en", region: str = "US") -> str:
    q = urllib.parse.quote(query)
    return f"https://news.google.com/rss/search?q={q}+when:2d&hl={lang}-{region}&gl={region}&ceid={region}:{lang}"


def _text(el, tag: str) -> str:
    x = el.find(tag)
    return html.unescape((x.text or "").strip()) if x is not None and x.text else ""


def parse_feed(xml_text: str) -> list[dict]:
    """RSS 2.0 or Atom -> [{title, url, source, published, summary}]."""
    out = []
    try:
        root = ET.fromstring(xml_text)
    except ET.ParseError:
        return out
    ns = {"a": "http://www.w3.org/2005/Atom"}
    items = root.findall(".//item") or root.findall(".//a:entry", ns)
    for it in items[:60]:
        if it.tag.endswith("entry"):
            title = _text(it, "{http://www.w3.org/2005/Atom}title")
            link_el = it.find("{http://www.w3.org/2005/Atom}link")
            url = link_el.get("href", "") if link_el is not None else ""
            pub = _text(it, "{http://www.w3.org/2005/Atom}updated")
            summary = _text(it, "{http://www.w3.org/2005/Atom}summary")
            src = ""
        else:
            title, url = _text(it, "title"), _text(it, "link")
            pub, summary = _text(it, "pubDate"), _text(it, "description")
            s = it.find("source")
            src = (s.get("url") or "") if s is not None else ""
            if s is not None and s.text and " - " not in title[-40:]:
                title = f"{title} - {s.text.strip()}"
        ts = None
        if pub:
            try:
                ts = email.utils.parsedate_to_datetime(pub).timestamp()
            except (TypeError, ValueError):
                try:
                    ts = dt.datetime.fromisoformat(pub.replace("Z", "+00:00")).timestamp()
                except ValueError:
                    ts = None
        summary = re.sub(r"<[^>]+>", " ", summary)
        summary = re.sub(r"\s+", " ", summary).strip()
        out.append({"title": title, "url": url, "source": src or url, "published": ts, "summary": summary[:600]})
    return out


def split_source(title: str) -> tuple[str, str]:
    """Google News titles end with ' - Source Name'."""
    m = re.match(r"^(.*)\s+-\s+([^-]{2,60})$", title or "")
    return (m.group(1).strip(), m.group(2).strip()) if m else (title, "")


def cluster_key(title: str) -> str:
    w = sorted(set(x for x in originality.words(title) if len(x) > 3))[:8]
    return hashlib.sha1(" ".join(w).encode()).hexdigest()[:10]


def same_story(a: str, b: str) -> bool:
    wa = {x for x in originality.words(a) if len(x) > 3}
    wb = {x for x in originality.words(b) if len(x) > 3}
    return bool(wa and wb) and len(wa & wb) / min(len(wa), len(wb)) >= 0.5


def fetch(ch: dict, d, timeout: int = 15) -> int:
    """Read the feeds and store new items. Returns how many were new."""
    lang = ch.get("content_language", "en")
    region = ch.get("region_code", "US")
    urls = [google_news_url(k, lang, region) for k in (ch.get("news_keywords") or [])[:6] if k.strip()]
    urls += [u for u in (ch.get("news_feeds") or [])[:10] if u.startswith("http")]
    new = 0
    existing = d.query("SELECT id, title, cluster FROM news WHERE fetched_at > ?", (time.time() - 3 * 86400,))
    for url in urls:
        try:
            r = requests.get(url, headers=UA, timeout=timeout)
            if r.status_code != 200:
                continue
            items = parse_feed(r.text)
        except requests.RequestException:
            continue
        for it in items:
            if not it["url"] or (it["published"] and it["published"] < time.time() - 3 * 86400):
                continue
            title, src_name = split_source(it["title"])
            dom = domain(it["source"]) or domain(it["url"])
            cl = next((e["cluster"] for e in existing if same_story(e["title"], title)), cluster_key(title))
            cur = d.execute("INSERT OR IGNORE INTO news(url,title,source,domain,published_at,fetched_at,summary,"
                            "cluster,trust) VALUES(?,?,?,?,?,?,?,?,?)",
                            (it["url"], title, src_name or dom, dom, it["published"] or time.time(), time.time(),
                             it["summary"], cl, trust(dom)))
            if cur.rowcount:
                new += 1
                existing.append({"title": title, "cluster": cl})
    d.execute("DELETE FROM news WHERE fetched_at < ?", (time.time() - 14 * 86400,))
    return new


def stories(d, min_sources: int = 2) -> list[dict]:
    """Unused stories confirmed by >= min_sources different sites, best first."""
    rows = d.query("SELECT * FROM news WHERE used=0 AND fetched_at > ? ORDER BY published_at DESC",
                   (time.time() - 2 * 86400,))
    groups: dict[str, list[dict]] = {}
    for r in rows:
        groups.setdefault(r["cluster"], []).append(r)
    out = []
    for cl, items in groups.items():
        doms = {}
        for it in items:
            doms.setdefault(it["domain"], it)
        if len(doms) < min_sources:
            continue
        srcs = sorted(doms.values(), key=lambda x: -(x["trust"] or 0))
        avg_trust = sum(x["trust"] or 0 for x in srcs[:3]) / min(3, len(srcs))
        if avg_trust < 0.5:
            continue
        newest = max(x["published_at"] or 0 for x in items)
        hours = max(0.5, (time.time() - newest) / 3600)
        score = avg_trust * (1 + 0.4 * (len(doms) - 1)) / (hours ** 0.5)
        out.append({"cluster": cl, "title": srcs[0]["title"], "score": round(score, 3), "hours": round(hours, 1),
                    "trust": round(avg_trust, 2),
                    "summary": " ".join(dict.fromkeys(x["summary"] for x in srcs[:3] if x["summary"]))[:900],
                    "sources": [{"name": x["source"] or x["domain"], "url": x["url"],
                                 "date": dt.datetime.fromtimestamp(x["published_at"] or time.time()).strftime("%Y-%m-%d")}
                                for x in srcs[:4]]})
    return sorted(out, key=lambda x: -x["score"])


def is_hot(story: dict) -> bool:
    return story["hours"] <= 3 and len(story["sources"]) >= 3 and story["trust"] >= 0.7


def mark_used(d, cluster: str) -> None:
    d.execute("UPDATE news SET used=1 WHERE cluster=?", (cluster,))


def sources_block(story: dict, lang: str = "en") -> str:
    head = {"tr": "Kaynaklar", "es": "Fuentes", "de": "Quellen", "fr": "Sources", "pt": "Fontes"}.get(lang, "Sources")
    lines = [f"{head} ({dt.date.today().isoformat()}):"]
    lines += [f"- {s['name']} ({s['date']}): {s['url']}" for s in story.get("sources") or []]
    return "\n".join(lines)


def copied(script: str, story: dict) -> bool:
    """True if the script copies long phrases from the source texts (5-word overlap)."""
    src = " ".join([story.get("title", ""), story.get("summary", "")])
    a, b = originality.shingles(script, 5), originality.shingles(src, 5)
    return bool(a) and len(a & b) / len(a) > 0.15
