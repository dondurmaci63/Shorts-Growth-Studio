"""v1.5 engine jobs: inbox, account management, morning summary and Google Drive storage.

A mixin for engine.Engine. The jobs run on the same single worker as video production, are small
and quota-aware, and none of them can break the autopilot (every failure is only logged).
"""

from __future__ import annotations

import datetime as dt
import logging
import time

from . import account, config, db, drive, inbox, quota, storage
from .i18n import LANGUAGE_NAMES_EN, t

log = logging.getLogger("shortsbot")


class Engine15:
    # ------------------------------------------------------------ scheduling
    def _tick15(self, ch: dict, d, now: dt.datetime) -> None:
        """Runs every scheduler tick for every channel, also when the autopilot is off."""
        connected_yt = (config.channel_dir(ch["id"]) / "token.json").exists()
        if ch.get("inbox", True) and inbox.token_path(ch["id"]).exists() and \
                self._due(d, "inbox_at", int(ch.get("inbox_minutes", 30) or 30) * 60):
            d.kv_set("inbox_at", time.time())
            self.submit(ch["id"], "mail")
        # morning summary at the chosen time (audience time zone)
        if ch.get("morning", True):
            h, m = (int(x) for x in (ch.get("morning_time") or "08:30").split(":"))
            today = now.strftime("%Y-%m-%d")
            if now.hour * 60 + now.minute >= h * 60 + m and d.kv_get("morning_day") != today:
                d.kv_set("morning_day", today)
                self.submit(ch["id"], "morning")
        # account care once a day (health, playlists, refresh ideas, community drafts)
        if connected_yt and self._due(d, "account_at", 20 * 3600):
            d.kv_set("account_at", time.time())
            self.submit(ch["id"], "account")
        # Drive storage every few hours
        st = self.cfg.get("storage", {})
        if st.get("enabled", True) and drive._token_path().exists() and \
                self._due(d, "drive_sync_try", int(st.get("every_hours", 6) or 6) * 3600):
            d.kv_set("drive_sync_try", time.time())
            self.submit(ch["id"], "sync")

    def _ui_lang_name(self) -> str:
        return LANGUAGE_NAMES_EN.get(self.lang, "English")

    # ------------------------------------------------------------ jobs
    def mail(self, ch: dict) -> None:
        """Read new mails and sort them."""
        d = db.for_channel(ch["id"])
        if not inbox.connected(ch["id"]):
            self._set(ch, "Gmail: " + t("not_connected", self.lang), 0)
            return
        self._set(ch, t("st_mail", self.lang), 20)
        new = inbox.fetch(ch, d)
        n = inbox.analyze(self.cfg, ch, d, self._ui_lang_name())
        important = d.query("SELECT subject, from_name, risk, category FROM mails WHERE analyzed=1 AND status='new' "
                            "AND priority>=2 AND received_at > ? ORDER BY received_at DESC",
                            (time.time() - 3600 * 2,)) if n else []
        for m in important[:3]:
            key = "⚠ " if m["risk"] else "✉ "
            log.info("[%s] %s%s: %s", ch["name"], key, m["from_name"], m["subject"])
        if important and ch.get("mail_notify", True):
            self._notify_owner(ch, d, "\n".join(
                [t("mail_notify_title", self.lang).format(n=len(important), name=ch["name"])]
                + [f"• {m['from_name']}: {m['subject'][:80]}" + (" ⚠" if m["risk"] else "") for m in important[:5]]),
                key=f"mail:{int(time.time() // 3600)}")
        self._set(ch, t("st_mail_done", self.lang).format(new=new, n=n), 100)

    def account(self, ch: dict) -> None:
        """Daily account care. Each part is independent."""
        d, yt, L = db.for_channel(ch["id"]), self._yt(ch), self.lang
        account.record_subs(d)
        lim = self.cfg["schedule"].get("quota_limit", 10000)
        steps = []
        if ch.get("health_check", True):
            steps.append(("health", lambda: account.health_check(ch, d, yt, L)))
        if ch.get("auto_playlists", True) and quota.can_spend(600, lim):
            steps.append(("playlists", lambda: account.organize_playlists(self.cfg, ch, d, yt)))
        week = time.strftime("%G-%V")
        if ch.get("refresh_old", True) and d.kv_get("refresh_week") != week:
            def refresh():
                d.kv_set("refresh_week", week)
                n = account.suggest_refresh(self.cfg, ch, d, self._ui_lang_name())
                if n and ch.get("refresh_auto") and quota.can_spend(60 * n, lim):
                    for s in d.query("SELECT id FROM suggestions WHERE kind='refresh' AND status='pending'"):
                        account.apply_refresh(self.cfg, d, yt, s["id"])
                return n
            steps.append(("refresh", refresh))
        if ch.get("community_drafts", True) and d.kv_get("community_week") != week:
            def community():
                d.kv_set("community_week", week)
                return account.community_drafts(self.cfg, ch, d)
            steps.append(("community", community))
        for i, (name, fn) in enumerate(steps):
            self._set(ch, t("st_account", L).format(step=t("acc_" + name, L)), int(100 * i / max(len(steps), 1)))
            try:
                n = fn()
                if n:
                    log.info("[%s] %s: %s", ch["name"], t("acc_" + name, L), n)
            except Exception as e:  # noqa: BLE001 - next part still runs
                log.info("[%s] %s skipped: %s", ch["name"], name, e)
        high = [a for a in account.open_alerts(d) if a["level"] == "high" and a["created_at"] > time.time() - 86400]
        if high:
            self._notify_owner(ch, d, "🚨 " + ch["name"] + "\n" + "\n".join("• " + a["title"] for a in high[:5]),
                               key="alerts:" + time.strftime("%Y-%m-%d"))
        self._set(ch, t("st_account_done", L), 100)

    def morning(self, ch: dict) -> None:
        d = db.for_channel(ch["id"])
        account.record_subs(d)
        title, body = account.morning(self.cfg, ch, d, self.lang)
        d.add_report("morning", title, body)
        d.kv_set("morning_latest", {"at": time.time(), "title": title, "body": body})
        if ch.get("morning_notify", True):
            self._notify_owner(ch, d, body, key="morning:" + time.strftime("%Y-%m-%d"))
        self._set(ch, title, 100)

    def sync(self, ch: dict) -> None:
        d = db.for_channel(ch["id"])
        if not drive.connected():
            return
        self._set(ch, t("st_sync", self.lang), 30)
        res = storage.sync(self.cfg, ch, d)
        sent = ", ".join(f"{t('sync_' + k, self.lang)} {v}" for k, v in res.items() if v)
        if sent:
            log.info("[%s] Google Drive: %s", ch["name"], sent)
        self._set(ch, t("st_sync_done", self.lang), 100)

    # ------------------------------------------------------------ helpers
    def _notify_owner(self, ch: dict, d, text: str, key: str) -> None:
        """Telegram / e-mail (if set up) + a desktop notification, once per key."""
        slot = "notified:" + key.split(":")[0]
        if d.kv_get(slot) == key:
            return
        d.kv_set(slot, key)
        self.toasts.append(text.splitlines()[0][:120])
        try:
            from .analytics import send_weekly
            send_weekly(self.cfg, text)
        except Exception as e:  # noqa: BLE001
            log.info("Notify failed: %s", e)
