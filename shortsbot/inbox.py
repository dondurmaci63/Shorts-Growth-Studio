"""Channel inbox (1.5): read the channel's e-mails, sort them and get them ready for the owner.

Each channel can connect its own Gmail (read-only: the app can never send, delete or change mail).
New mails are sorted into sponsor / collaboration / fan / business / platform / spam / other.
Sponsor offers get a short summary (brand, money, what they want, deadline), risky ones (fake
sponsor mails with files to download or log-in links are a common way to steal YouTube channels)
get a warning, and important ones get a reply draft. The owner always sends replies himself.

One small AI call per batch; without AI the rules below still sort everything.
"""

from __future__ import annotations

import base64
import html
import json
import logging
import re
import time
import urllib.parse
from email.utils import parseaddr

from . import config
from .llm import LLM

log = logging.getLogger("shortsbot")
SCOPES = ["https://www.googleapis.com/auth/gmail.readonly"]
GMAIL_LIBRARY = "https://console.cloud.google.com/apis/library/gmail.googleapis.com"
CATEGORIES = ("sponsor", "collab", "fan", "business", "platform", "spam", "other")

_PLATFORM_FROM = re.compile(r"@(youtube\.com|google\.com|accounts\.google\.com|tiktok\.com|instagram\.com|"
                            r"mail\.instagram\.com|facebookmail\.com)$", re.I)
_SPONSOR = re.compile(r"\b(sponsor\w*|brand deal|paid (partnership|promotion|collab\w*)|promot(e|ion)|"
                      r"advertis\w*|campaign|integration|budget|rate card|media kit|affiliate|"
                      r"işbirliği|reklam|tanıtım|ücret|kampanya|sponsorluk)\b", re.I)
_COLLAB = re.compile(r"\b(collab\w*|feature (you|your)|work together|guest|podcast|interview|ortak video|"
                     r"birlikte video)\b", re.I)
_FAN = re.compile(r"\b(love your (videos|channel|content)|big fan|huge fan|thank you for (your|the) videos|"
                  r"you inspired|keep it up|hayranın|videolarını çok seviyorum|kanalını çok seviyorum)\b", re.I)
_SPAM = re.compile(r"(\bunsubscribe\b.*\bnewsletter\b|crypto giveaway|bitcoin|forex signal|grow your channel fast|"
                   r"buy (subscribers|views)|1000 subscribers in|seo services|guest post|backlink|"
                   r"abone (satın|kasma)|izlenme satın)", re.I | re.S)
_RISK_TEXT = re.compile(r"(download (the|our) (app|software|game|contract|brief|file)|install (the|our)|"
                        r"\.(exe|scr|bat|cmd|msi|lnk)\b|your password|log ?in (with|to) your (google|youtube)|"
                        r"verify your (account|channel)|enter your (google|youtube) (password|credentials)|"
                        r"crypto wallet|seed phrase|wetransfer\.com|mega\.nz|mediafire\.com|"
                        r"şifreni(zi)? (gir|paylaş)|programı (indir|kur))", re.I)
_RISK_FILE = re.compile(r"\.(zip|rar|7z|exe|scr|iso|img|lnk|js|bat|cmd|msi|pdf\.exe)$", re.I)
_URGENT = re.compile(r"\b(copyright|claim|strike|community guidelines|terminated|suspended|removed|age-restricted|"
                     r"monetization|demonetized|policy|violation|telif|uyarı|kaldırıldı|askıya)\b", re.I)

SCHEMA = {"type": "object", "properties": {"items": {"type": "array", "items": {"type": "object", "properties": {
    "id": {"type": "string"}, "category": {"type": "string", "enum": list(CATEGORIES)},
    "priority": {"type": "integer"}, "summary": {"type": "string"}, "brand": {"type": "string"},
    "amount": {"type": "number"}, "currency": {"type": "string"}, "deliverables": {"type": "string"},
    "deadline": {"type": "string"}, "risk": {"type": "string"}, "reply": {"type": "string"}},
    "required": ["id", "category", "priority", "summary", "brand", "amount", "currency", "deliverables",
                 "deadline", "risk", "reply"], "additionalProperties": False}}},
    "required": ["items"], "additionalProperties": False}


class InboxError(RuntimeError):
    pass


# ------------------------------------------------------------------ sign-in
def token_path(channel_id: str):
    return config.channel_dir(channel_id) / "gmail_token.json"


def _creds(channel_id: str, interactive: bool = False):
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials

    p = token_path(channel_id)
    creds = None
    if p.exists() and not interactive:
        creds = Credentials.from_authorized_user_file(str(p), SCOPES)
    if creds and creds.expired and creds.refresh_token:
        try:
            creds.refresh(Request())
            p.write_text(creds.to_json(), encoding="utf-8")
        except Exception:
            creds = None
    if not creds or not creds.valid:
        if not interactive:
            raise InboxError("Gmail is not connected")
        from google_auth_oauthlib.flow import InstalledAppFlow
        secret = config.find_client_secret()
        if not secret.exists():
            raise InboxError("client_secret.json not found")
        creds = InstalledAppFlow.from_client_secrets_file(str(secret), SCOPES).run_local_server(
            port=0, prompt="select_account consent")
        p.write_text(creds.to_json(), encoding="utf-8")
    return creds


def connected(channel_id: str) -> bool:
    try:
        _creds(channel_id)
        return True
    except Exception:
        return False


def connect(channel_id: str) -> str:
    """Sign in with the channel's Google account. Returns its e-mail address."""
    _creds(channel_id, interactive=True)
    return _service(channel_id).users().getProfile(userId="me").execute().get("emailAddress", "")


def disconnect(channel_id: str) -> None:
    token_path(channel_id).unlink(missing_ok=True)


def _service(channel_id: str):
    from googleapiclient.discovery import build
    return build("gmail", "v1", credentials=_creds(channel_id), cache_discovery=False)


def _explain(e: Exception) -> Exception:
    text = str(e)
    if "accessNotConfigured" in text or "has not been used" in text or "SERVICE_DISABLED" in text:
        return InboxError(f"Gmail API is off in your Cloud project. Enable it: {GMAIL_LIBRARY}")
    return e


# ------------------------------------------------------------------ reading
def _text_of(payload: dict) -> tuple[str, list[str]]:
    """Plain text of a message (HTML turned into text) and its attachment names."""
    plain, rich, files = [], [], []

    def walk(part):
        mime = part.get("mimeType", "")
        if part.get("filename"):
            files.append(part["filename"])
        data = part.get("body", {}).get("data")
        if data and not part.get("filename"):
            raw = base64.urlsafe_b64decode(data + "=" * (-len(data) % 4)).decode("utf-8", "replace")
            (plain if mime == "text/plain" else rich if mime == "text/html" else plain).append(raw)
        for p in part.get("parts") or []:
            walk(p)
    walk(payload)
    text = "\n".join(plain).strip()
    if not text and rich:
        text = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", "\n".join(rich), flags=re.S | re.I)
        text = html.unescape(re.sub(r"<[^>]+>", " ", text))
    text = re.sub(r"\n\s*\n+", "\n\n", re.sub(r"[ \t]+", " ", text)).strip()
    return text[:6000], files


def fetch(ch: dict, d, days: int = 3, limit: int = 40) -> int:
    """Get new mails of the last few days. Returns how many were new."""
    try:
        svc = _service(ch["id"])
        q = f"newer_than:{days}d -in:sent -in:chats -in:drafts"
        ids = [m["id"] for m in svc.users().messages().list(userId="me", q=q, maxResults=limit).execute()
               .get("messages") or []]
        known = {r["id"] for r in d.query(
            f"SELECT id FROM mails WHERE id IN ({','.join('?' * len(ids))})", ids)} if ids else set()
        new = 0
        for mid in ids:
            if mid in known:
                continue
            m = svc.users().messages().get(userId="me", id=mid, format="full").execute()
            if "SPAM" in (m.get("labelIds") or []) or "TRASH" in (m.get("labelIds") or []):
                continue
            headers = {h["name"].lower(): h["value"] for h in m.get("payload", {}).get("headers", [])}
            name, addr = parseaddr(headers.get("from", ""))
            body, files = _text_of(m.get("payload", {}))
            d.execute("INSERT OR IGNORE INTO mails(id,thread_id,received_at,from_addr,from_name,subject,snippet,body,"
                      "attachments,status,analyzed) VALUES(?,?,?,?,?,?,?,?,?,'new',0)",
                      (mid, m.get("threadId"), int(m.get("internalDate", 0)) / 1000 or time.time(), addr.lower(),
                       name or addr, headers.get("subject", "")[:300], html.unescape(m.get("snippet", ""))[:400],
                       body, json.dumps(files)))
            new += 1
        d.execute("DELETE FROM mails WHERE received_at < ? AND status != 'new'", (time.time() - 120 * 86400,))
        return new
    except InboxError:
        raise
    except Exception as e:
        raise _explain(e) from e


# ------------------------------------------------------------------ sorting
def rules(m: dict) -> dict:
    """Sorting without AI: category, priority and risk from sender, words and attachments."""
    text = f"{m.get('subject', '')}\n{m.get('body') or m.get('snippet') or ''}"
    addr = m.get("from_addr") or ""
    files = json.loads(m.get("attachments") or "[]")
    cat = "other"
    if _PLATFORM_FROM.search(addr):
        cat = "platform"
    elif _SPAM.search(text):
        cat = "spam"
    elif _SPONSOR.search(text):
        cat = "sponsor"
    elif _COLLAB.search(text):
        cat = "collab"
    elif _FAN.search(text):
        cat = "fan"
    prio = 1
    if cat == "platform" and _URGENT.search(text):
        prio = 3
    elif cat in ("sponsor", "collab"):
        prio = 2
    risk = ""
    if cat in ("sponsor", "collab", "business", "other"):
        bad_files = [f for f in files if _RISK_FILE.search(f)]
        if bad_files:
            risk = "file: " + ", ".join(bad_files[:3])
        elif _RISK_TEXT.search(text):
            risk = "text: " + _RISK_TEXT.search(text).group(0)[:40]
    amount = 0.0
    money = re.search(r"(\$|€|£|USD|EUR|TL|₺)\s?(\d[\d.,]*)|(\d[\d.,]*)\s?(\$|€|£|USD|EUR|TL|₺)", text)
    cur = ""
    if money and cat == "sponsor":
        num = (money.group(2) or money.group(3) or "0").replace(",", "")
        try:
            amount = float(num.rstrip("."))
        except ValueError:
            amount = 0.0
        cur = (money.group(1) or money.group(4) or "").replace("$", "USD").replace("€", "EUR").replace(
            "£", "GBP").replace("₺", "TRY").replace("TL", "TRY")
    return {"category": cat, "priority": prio, "risk": risk, "amount": amount, "currency": cur}


def analyze(cfg: dict, ch: dict, d, ui_lang: str = "Turkish", batch: int = 12) -> int:
    """Sort new mails (rules, then one AI call for the batch). Returns how many were sorted."""
    rows = d.query("SELECT * FROM mails WHERE analyzed=0 ORDER BY received_at DESC LIMIT ?", (batch,))
    if not rows:
        return 0
    base = {r["id"]: rules(r) for r in rows}
    ai: dict[str, dict] = {}
    llm = LLM(cfg)
    if llm.ready():
        from .brain import table
        data = [{"id": r["id"], "from": f"{r['from_name']} <{r['from_addr']}>", "subject": r["subject"],
                 "text": (r["body"] or r["snippet"] or "")[:700], "files": ", ".join(json.loads(r["attachments"] or "[]"))[:80]}
                for r in rows if base[r["id"]]["category"] != "spam"]
        if data:
            try:
                res = llm.json(
                    "You are the business manager of a YouTube channel. You sort its e-mail, spot scams "
                    "(fake sponsors that send files to download, log-in pages or ask for passwords are a common way "
                    "to steal channels) and write short, polite reply drafts. Never accept terms, never share "
                    "personal or payment data.",
                    f"Channel: {ch.get('youtube_title') or ch.get('name')} ({ch.get('niche')})\nMails:\n"
                    + table(data, ["id", "from", "subject", "text", "files"], {"text": 700, "subject": 120})
                    + f"\n\nFor each id: category (sponsor = brand pays for promotion, collab = another creator, "
                    "fan, business = press/agency/other work, platform = YouTube/Google/TikTok notices, spam, other); "
                    "priority 1 normal, 2 important, 3 urgent (copyright, strikes, account problems, offers with a "
                    f"deadline); summary: max 25 words in {ui_lang}; brand, amount (0 if none), currency, "
                    f"deliverables, deadline (empty if none); risk: empty or a short reason in {ui_lang} if it looks "
                    "like a scam or phishing; reply: a short, warm reply draft in the mail's language for sponsor, "
                    "collab, business and fan mails (sponsors: thank them, ask for brief, budget, timeline and usage "
                    "rights; never agree to a price), empty for spam, platform and risky mails.",
                    SCHEMA, max_tokens=5000)
                ai = {it["id"]: it for it in res.get("items") or [] if it.get("id") in base}
            except Exception as e:  # noqa: BLE001 - rules are enough for now
                log.info("Inbox AI skipped: %s", e)
    n = 0
    for r in rows:
        b, a = base[r["id"]], ai.get(r["id"], {})
        cat = a.get("category") if a.get("category") in CATEGORIES else b["category"]
        if b["category"] in ("platform", "spam"):
            cat = b["category"]  # sender / spam rules win
        risk = (a.get("risk") or "").strip() or b["risk"]
        prio = max(int(a.get("priority") or 1), b["priority"]) if cat != "spam" else 0
        offer = {}
        if cat in ("sponsor", "collab", "business"):
            offer = {"brand": (a.get("brand") or r["from_name"] or "").strip()[:80],
                     "amount": float(a.get("amount") or b["amount"] or 0),
                     "currency": (a.get("currency") or b["currency"] or "").strip()[:8],
                     "deliverables": (a.get("deliverables") or "").strip()[:200],
                     "deadline": (a.get("deadline") or "").strip()[:60]}
        draft = "" if risk or cat in ("spam", "platform") else (a.get("reply") or "").strip()[:1500]
        d.execute("UPDATE mails SET category=?, priority=?, summary=?, offer=?, risk=?, draft=?, analyzed=1 WHERE id=?",
                  (cat, prio, (a.get("summary") or r["snippet"] or "")[:300], json.dumps(offer, ensure_ascii=False),
                   risk[:200], draft, r["id"]))
        n += 1
    return n


def compose_link(m: dict, account_email: str = "") -> str:
    """Opens the reply in Gmail (in the browser) with the draft filled in; the owner presses Send."""
    subject = m.get("subject") or ""
    if not subject.lower().startswith("re:"):
        subject = "Re: " + subject
    q = {"view": "cm", "fs": "1", "to": m.get("from_addr", ""), "su": subject, "body": m.get("draft") or ""}
    if account_email:
        q["authuser"] = account_email
    return "https://mail.google.com/mail/?" + urllib.parse.urlencode(q)


def open_link(m: dict, account_email: str = "") -> str:
    base = f"https://mail.google.com/mail/u/{urllib.parse.quote(account_email)}/" if account_email else \
        "https://mail.google.com/mail/u/0/"
    return base + f"#all/{m.get('thread_id') or m.get('id')}"
