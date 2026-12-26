"""Small windows and background chores: logs, bug report, updates, reports, video details, tray."""

from __future__ import annotations

import datetime as dt
import logging
import os
import subprocess
import sys
import threading
import time
import tkinter as tk
import urllib.parse
import webbrowser
from tkinter import ttk

from .. import __version__, brain, config, db, errors, figures, updater
from . import theme
from .texts import num, pct, tx

log = logging.getLogger("shortsbot")


def open_path(path: str) -> None:
    try:
        if sys.platform == "win32":
            os.startfile(path)  # noqa: S606
        else:
            subprocess.Popen(["xdg-open", path])
    except OSError as e:
        log.warning("Could not open %s: %s", path, e)


def window(app, title: str, size: str = "680x460") -> tk.Toplevel:
    win = tk.Toplevel(app.root)
    win.title(title)
    win.geometry(size)
    win.transient(app.root)
    win.configure(background=app.colors["bg"])
    return win


def text_window(app, title: str, text: str, buttons: list[tuple] = ()) -> tuple[tk.Toplevel, tk.Text]:
    win = window(app, title)
    bar = ttk.Frame(win, padding=8)
    bar.pack(side="bottom", fill="x")
    ttk.Button(bar, text=tx("close"), command=win.destroy).pack(side="right")
    for label, cmd in buttons:
        ttk.Button(bar, text=label, command=cmd).pack(side="left", padx=(0, 6))
    box = theme.text_box(win, app.colors, height=10, state="disabled")
    scroll = ttk.Scrollbar(win, orient="vertical", command=box.yview)
    box.configure(yscrollcommand=scroll.set)
    scroll.pack(side="right", fill="y", pady=(8, 0))
    box.pack(fill="both", expand=True, padx=(8, 0), pady=(8, 0))
    theme.set_text(box, text)
    return win, box


# ---------------------------------------------------------------- logs and bug report
def log_tail(lines: int) -> str:
    try:
        with config.LOG_PATH.open("rb") as f:
            f.seek(max(0, f.seek(0, 2) - 200_000))
            return "\n".join(f.read().decode("utf-8", "replace").splitlines()[-lines:])
    except OSError:
        return ""


def log_window(app) -> None:
    def load(box):
        app.background(lambda: log_tail(300), lambda text: box.winfo_exists() and (theme.set_text(box, text), box.see("end")))
    _win, box = text_window(app, tx("logs"), tx("loading"))
    load(box)


def environment_line(app) -> str:
    return (f"UI {app.cfg['ui'].get('language')} - AI {app.cfg['llm'].get('provider')} - "
            f"channels {len(app.cfg['channels'])} - v{__version__} {config.installed_version().get('sha', '')[:7]}")


def bug_window(app) -> None:
    found = errors.pending()
    win = window(app, tx("report_bug"), "600x420")
    body = ttk.Frame(win, padding=12)
    body.pack(fill="both", expand=True)
    theme.wrap(ttk.Label(body, text=tx("bug_hint"), width=1, anchor="w")).pack(fill="x")
    include = tk.BooleanVar(win, True)
    bar = ttk.Frame(body)
    bar.pack(side="bottom", fill="x", pady=(8, 0))
    ttk.Checkbutton(body, text=tx("bug_logs"), variable=include).pack(side="bottom", anchor="w")
    box = theme.text_box(body, app.colors, height=6)
    box.pack(fill="both", expand=True, pady=8)

    def send():
        desc = box.get("1.0", "end").strip()
        title = "[Bug] " + (desc.splitlines()[0][:80] if desc else "Problem report")
        text = f"{desc or '-'}\n\n{environment_line(app)}"
        logs = log_tail(40) if include.get() else ""
        repo, token = app.cfg["update"]["repo"], (app.cfg["update"].get("github_token") or "").strip()
        sigs = [e["sig"] for e in found]
        win.destroy()
        if not token:
            webbrowser.open(errors.issue_url(repo, title, text, logs, found))
            errors.mark_reported(sigs)
            return

        def done(_link):
            errors.mark_reported(sigs)
            app.info(tx("bug_sent"))

        def failed(_text):
            webbrowser.open(errors.issue_url(repo, title, text, logs, found))
        app.background(lambda: errors.submit(repo, token, title, text, logs, found), done, failed)
    ttk.Button(bar, text=tx("send"), style="Accent.TButton", command=send).pack(side="left")
    ttk.Button(bar, text=tx("cancel"), command=win.destroy).pack(side="right")


def auto_report(app) -> None:
    """With a GitHub token new errors are sent by themselves; runs off the UI thread."""
    u = app.cfg["update"]
    token = (u.get("github_token") or "").strip()
    found = errors.pending() if token and u.get("auto_report", True) else []
    if not found:
        return
    line = environment_line(app)
    for e in found:
        errors.submit(u["repo"], token, f"[Bug] Auto report: {e['where']} {urllib.parse.quote(e['type'])}",
                      f"Sent automatically.\n\n{line}", "", [e])
        errors.mark_reported([e["sig"]])
    log.info("Error reports sent: %d", len(found))


# ---------------------------------------------------------------- updates
CHECK_EVERY, RETRY = 6 * 3600 * 1000, 15 * 60 * 1000   # ms; the app stays open in the tray for days


def _found(app, info: dict) -> bool:
    """Remember the new version and show the button; from the tray say it once per version."""
    known = (app.update_info or {}).get("latest_sha")
    app.update_info = info if info.get("available") else None
    if not app.update_info:
        return False
    app.show_update_button()
    if app.hidden and app.tray is not None and info["latest_sha"] != known:
        app.tray.notify(tx("update_tray", v=info.get("version") or ""), "SG Studio")
    return True


def watch_updates(app) -> None:
    """Look for a new version now and every few hours (sooner when there was no internet)."""
    def look():
        try:
            return updater.check(app.cfg)
        except Exception as e:  # noqa: BLE001 - no internet is not a fault to report
            log.info("Update check: %s", e)
            return None

    def done(info):
        if info:
            _found(app, info)
        again(CHECK_EVERY if info else RETRY)

    def again(ms):
        if not app.closed.is_set():
            app.root.after(ms, lambda: watch_updates(app))
    if app.closed.is_set():
        return
    if app.cfg["update"].get("check_on_start", True):
        app.background(look, done)
    else:
        again(CHECK_EVERY)


def check_update(app) -> None:
    """The owner's own click."""
    app.background(lambda: updater.check(app.cfg),
                   lambda info: do_update(app) if _found(app, info) else app.info(tx("up_to_date")))


def do_update(app) -> None:
    info = app.update_info
    if not info:
        return
    if app.busy():
        app.info(tx("busy_wait"))
        return
    version = info.get("version") or info.get("message", "")
    if not app.ask(tx("update_ask", v=version, notes=(info.get("notes") or "")[:900])):
        return
    app.say(tx("downloading"))

    def work():
        for ch in app.cfg["channels"]:
            updater.backup_database(config.channel_dir(ch["id"]) / "shortsbot.db", ch["id"])
        updater.launch_helper(app.cfg, updater.download(app.cfg, info["latest_sha"]), info)
    app.background(work, lambda _: app.quit())


def _changelog() -> list[str]:
    try:
        return (config.APP_DIR / "CHANGELOG.md").read_text(encoding="utf-8").split("\n## ")[1:]
    except OSError:
        return []


def release_notes(app) -> None:
    text_window(app, tx("release_notes"), "\n\n".join("v" + s.strip() for s in _changelog()))


def startup_tasks(app) -> None:
    """Once, shortly after the window is up: what's new, update check, error report."""
    if app.closed.is_set():
        return
    first = db.for_channel(app.cfg["channels"][0]["id"])
    seen = first.kv_get("seen_version")
    if seen != __version__:
        first.kv_set("seen_version", __version__)
        sections = _changelog()
        if sections and (seen or config.installed_version()) and not app.hidden:
            text_window(app, tx("whats_new"), "v" + sections[0].strip())
    watch_updates(app)
    app.background(lambda: auto_report(app), failed=lambda e: log.warning("Automatic error report failed: %s", e))


# ---------------------------------------------------------------- statistics details
def report_text(d) -> str:
    out = []
    y = brain.ypp_progress(d)
    if y:
        out.append(tx("ypp", subs=num(y.get("subs")), views=num(y.get("shorts_views"))))
    hours = brain.best_hours(d)[:3]
    if hours:
        out.append(tx("best_hours", x=", ".join(f"{h['hour']:02d}:00" for h in hours)))
    looks = figures.groups(d, lambda r: r.get("style") or "-", 90)
    if looks:
        out.append(tx("best_looks", x=", ".join(f"{g['group']} {num(g['views_48h'])} ({g['videos']})" for g in looks)))
    reports = d.query("SELECT created_at, title, body FROM reports ORDER BY id DESC LIMIT 7")
    for r in reports:
        out.append(f"{dt.datetime.fromtimestamp(r['created_at']):%d.%m %H:%M}  {r['title']}\n{r['body']}")
    if not reports:
        out.append(tx("no_reports"))
    return "\n\n".join(out)


def channel_report(app, cid: str) -> None:
    name = app.channel(cid)["name"]
    _win, box = text_window(app, f"{tx('channel_report')} - {name}", tx("loading"))
    app.background(lambda: report_text(db.for_channel(cid)),
                   lambda text: box.winfo_exists() and theme.set_text(box, text))


def _video_text(app, cid: str, row: dict) -> str:
    d = db.for_channel(cid)
    out = [row.get("title") or "", tx("v_" + row["verdict"])]
    if row.get("times") is not None:
        out.append(tx("times_usual", x=num(row["times"], 1)))
    out.append(f"{tx('views')}: {num(row.get('views'))}   {tx('watched')}: {pct(row.get('avg_view_pct') or None)}")
    vid = row["youtube_id"]
    saved = (d.kv_get("curves") or {}).get(vid)
    if (not saved or time.time() - saved["at"] > 86400) and app.engine.is_connected(cid) and row.get("live_at"):
        try:
            points = app.engine.youtube_for(cid).retention_curve(vid, dt.date.fromtimestamp(row["live_at"]))
            saved = {"at": time.time(), "points": points}
            keep = dict(sorted((d.kv_get("curves") or {}).items(), key=lambda kv: -kv[1]["at"])[:40])
            d.kv_set("curves", {**keep, vid: saved})
        except Exception as e:  # noqa: BLE001 - too few views or Analytics off: the rest stays
            log.info("Retention curve: %s", str(e)[:200])
    seconds = d.one("SELECT avg_view_duration s, avg_view_pct p FROM stats WHERE youtube_id=? AND avg_view_pct>0 "
                    "ORDER BY taken_at DESC LIMIT 1", (vid,))
    if saved and seconds and seconds["s"]:
        e = figures.explain_retention([tuple(p) for p in saved["points"]], seconds["s"] * 100 / seconds["p"])
        if e:
            out.append(tx("retention", start=e["start"], at=num(e["drop_at"], 0), end=e["end"]))
    return "\n\n".join(out)


def video_detail(app, cid: str, row: dict) -> None:
    link = f"https://www.youtube.com/shorts/{row['youtube_id']}"
    _win, box = text_window(app, tx("video_detail"), tx("loading"),
                            [(tx("open_youtube"), lambda: webbrowser.open(link))])
    app.background(lambda: _video_text(app, cid, row), lambda text: box.winfo_exists() and theme.set_text(box, text))


# ---------------------------------------------------------------- tray
def make_tray(app):
    """Raises if pystray / Pillow are missing. The picture is loaded in the tray's own thread."""
    import pystray
    from PIL import Image

    def item(key, fn, **kw):
        return pystray.MenuItem(tx(key), lambda *_: app.post(fn), **kw)

    def stop_start():
        sch = app.cfg["schedule"]
        sch["paused"] = not sch.get("paused")
        app.save()

    def make_all():
        for ch in app.cfg["channels"]:
            if ch.get("autopilot", True):
                app.make_video(ch["id"])

    menu = pystray.Menu(item("tray_open", app.show_window, default=True), item("make_now", make_all),
                        pystray.MenuItem(lambda _: tx("start_all" if app.cfg["schedule"].get("paused") else "stop_all"),
                                         lambda *_: app.post(stop_start)),
                        pystray.Menu.SEPARATOR, item("tray_quit", app.quit))
    icon = pystray.Icon("sgstudio", title="SG Studio", menu=menu)

    def run():
        try:
            png = config.APP_DIR / "logo.png"
            icon.icon = (Image.open(png).convert("RGBA").resize((64, 64)) if png.exists()
                         else Image.new("RGBA", (64, 64), (76, 139, 245, 255)))
            icon.run()
        except Exception as e:  # noqa: BLE001
            log.warning("Tray: %s", e)
            app.post(app.root.iconify)
    threading.Thread(target=run, daemon=True, name="tray").start()
    return icon
