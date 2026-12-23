"""Hallet: the jobs YouTube leaves to the owner, one by one. A button copies, opens the page and shows the file."""

from __future__ import annotations

import copy
import webbrowser
from pathlib import Path
from tkinter import ttk

from .. import community, db, profile, todo
from . import theme, tools
from .channel import reveal
from .texts import tx


def open_todo(app) -> None:
    """One window for all channels; a second press brings the open one to the front."""
    old = getattr(app, "todo", None)
    if old is not None and old.win.winfo_exists():
        old.win.lift()
        return
    cfg = copy.deepcopy(app.cfg)

    def show(items):
        now = getattr(app, "todo", None)
        if now is not None and now.win.winfo_exists():
            return
        if items:
            app.todo = Todo(app, items)
        else:
            app.info(tx("todo_none"))
    app.background(lambda: todo.items(cfg), show)


class Todo:
    def __init__(self, app, items: list[dict]):
        self.app, self.items, self.at = app, items, 0
        self.win = tools.window(app, tx("todo_title"), "620x460")
        bar = ttk.Frame(self.win, padding=(14, 8, 14, 14))
        bar.pack(side="bottom", fill="x")
        self.go_btn = ttk.Button(bar, text=tx("todo_go"), style="Accent.TButton", command=self.go)
        self.go_btn.pack(side="left")
        self.done_btn = ttk.Button(bar, text=tx("todo_done"), command=lambda: self.finish(True))
        self.done_btn.pack(side="left", padx=8)
        self.skip_btn = ttk.Button(bar, text=tx("dismiss"), command=lambda: self.finish(False))
        self.skip_btn.pack(side="left")
        ttk.Button(bar, text=tx("close"), command=self.win.destroy).pack(side="right")
        self.body = None
        self.draw()

    @property
    def item(self) -> dict:
        return self.items[self.at]

    def draw(self) -> None:
        if self.body is not None:
            self.body.destroy()
        item, c = self.item, self.app.colors
        self.body = ttk.Frame(self.win, padding=(14, 14, 14, 0))
        self.body.pack(fill="both", expand=True)
        ttk.Label(self.body, text=f"{self.at + 1}/{len(self.items)}", style="Muted.TLabel").pack(anchor="w")
        theme.wrap(ttk.Label(self.body, text=f"{item['channel']} - {tx('todo_' + item['kind'])}", style="Head.TLabel",
                             width=1, anchor="w", justify="left")).pack(fill="x", pady=(2, 6))
        how = tx("todo_how_" + item["kind"])
        if item["kind"] == "name":
            how = tx("todo_how_name", old=item["title"])
        elif item["image"]:
            how += " " + tx("todo_picture")
        theme.wrap(ttk.Label(self.body, text=how, width=1, anchor="w", justify="left")).pack(fill="x")
        theme.wrap(ttk.Label(self.body, text=tx("todo_account"), style="Muted.TLabel", width=1, anchor="w",
                             justify="left")).pack(fill="x", pady=(4, 8))
        if item["text"]:
            lines = sum(1 + len(x) // 65 for x in item["text"].split("\n"))
            box = theme.text_box(self.body, c, height=max(1, min(7, lines)))
            theme.set_text(box, item["text"])
            box.configure(state="disabled")
            box.pack(fill="x")
        for i, option in enumerate(item["options"]):
            row = ttk.Frame(self.body)
            row.pack(fill="x", pady=(6, 0))
            ttk.Button(row, text=tx("copy"), command=lambda o=option: self._copy(o)).pack(side="right", padx=(8, 0))
            theme.wrap(ttk.Label(row, text=f"{i + 1}. {option}", width=1, anchor="w", justify="left")).pack(
                side="left", fill="x", expand=True)

    def _copy(self, text: str) -> None:
        self.app.root.clipboard_clear()
        self.app.root.clipboard_append(text)

    def _gone(self) -> bool:
        """The post was shared, changed or dismissed somewhere else meanwhile."""
        item = self.item
        if item["kind"] not in ("post", "poll"):
            return False
        post = community.get(db.for_channel(item["cid"]), item["id"])
        if not post or post["status"] != "ready":
            return True
        item.update(text=post["text"], options=post["options"])
        return False

    def go(self) -> None:
        """Everything of this job in one press: text copied, file shown, the right page opened."""
        if self._gone():
            self._next()
            return
        item = self.item
        self.draw()
        if item["text"]:
            self._copy(item["text"])
        if item["kind"] == "logo":
            ch = copy.deepcopy(self.app.channel(item["cid"]))
            self.app.background(lambda: profile.draw(ch, db.for_channel(ch["id"]))["logo"],
                                lambda path: self._open(item, Path(path)))
        else:
            self._open(item, Path(item["image"]) if item["image"] else None)

    def _open(self, item: dict, file: Path | None) -> None:
        if file and file.exists():
            reveal(file)
        webbrowser.open(item["url"])

    def finish(self, done: bool) -> None:
        todo.finish(self.item, done)
        self.app.changed()
        self._next()

    def _next(self) -> None:
        self.at += 1
        while self.at < len(self.items) and self._gone():
            self.at += 1
        if self.at < len(self.items):
            self.draw()
        else:
            self.win.destroy()
            self.app.say(tx("todo_finished"))
