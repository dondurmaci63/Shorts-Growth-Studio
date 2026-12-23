"""Base of every page: built once, shows what `read` returned."""

from __future__ import annotations

from tkinter import ttk

from .texts import tx


class Page(ttk.Frame):
    read = None  # static function (cfg, engine, args) -> data, run in the reader thread

    def __init__(self, app, parent):
        super().__init__(parent)
        self.app, self.c = app, app.colors
        self.data = None
        self.problem = ttk.Label(self, style="Warn.TLabel", anchor="w")
        self.build()

    def build(self) -> None:
        raise NotImplementedError

    def args(self) -> dict:
        return {}

    def set_args(self, **args) -> None:
        pass

    def show(self, data) -> None:
        self.data = data

    def error(self, text: str) -> None:
        if not text:
            self.problem.pack_forget()
            return
        self.problem.configure(text=tx("page_error", e=text))
        first = next((w for w in self.pack_slaves() if w is not self.problem), None)
        self.problem.pack(fill="x", before=first) if first else self.problem.pack(fill="x")

    def title(self, key: str) -> ttk.Frame:
        """Page heading with room for buttons on the right."""
        row = ttk.Frame(self)
        row.pack(fill="x", pady=(0, 8))
        ttk.Label(row, text=tx(key), style="Title.TLabel").pack(side="left")
        return row


class Picker(ttk.Combobox):
    """A read-only list of (key, label)."""

    def __init__(self, parent, items: list[tuple], key="", command=None, **kw):
        super().__init__(parent, state="readonly", font="SG", **kw)
        self.set_items(items, key)
        if command:
            self.bind("<<ComboboxSelected>>", lambda e: command())

    def set_items(self, items: list[tuple], key="") -> None:
        self.ids = [k for k, _ in items]
        self.configure(values=[label for _, label in items])
        if items:
            self.current(self.ids.index(key) if key in self.ids else 0)

    def key(self):
        i = self.current()
        return self.ids[i] if i >= 0 else ""
