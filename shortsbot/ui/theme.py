"""Colours, ttk styles, DPI and the few shared widgets. Flat and still: no animation anywhere."""

from __future__ import annotations

import sys
import tkinter as tk
from tkinter import font as tkfont
from tkinter import ttk

COLORS = {
    "dark": {"bg": "#15171c", "panel": "#1d2027", "card": "#22262e", "line": "#343945", "text": "#e8eaef",
             "muted": "#9aa1ad", "accent": "#4c8bf5", "on_accent": "#ffffff", "warn": "#f2b441", "field": "#191c22",
             "select": "#2f4a78", "series": ["#4c8bf5", "#f2b441", "#4fc08d", "#e06c9f", "#a78bfa", "#56c2d6"]},
    "light": {"bg": "#f3f4f6", "panel": "#e9ebef", "card": "#ffffff", "line": "#cfd3da", "text": "#1c1f26",
              "muted": "#5b6270", "accent": "#1f5fd0", "on_accent": "#ffffff", "warn": "#8a5a00", "field": "#ffffff",
              "select": "#cfdffb", "series": ["#1f5fd0", "#b26a00", "#1d7a4f", "#b0306a", "#6b3fc4", "#0f7287"]},
}


def set_dpi_awareness() -> None:
    """Sharp text on scaled Windows screens; must run before the first window."""
    if sys.platform == "win32":
        try:
            import ctypes
            try:
                ctypes.windll.shcore.SetProcessDpiAwareness(1)
            except (AttributeError, OSError):
                ctypes.windll.user32.SetProcessDPIAware()
        except Exception:  # noqa: BLE001 - only affects sharpness
            pass


SCALE = 1.0


def px(n: int) -> int:
    return int(n * SCALE)


def _tick_box(root: tk.Tk, s: ttk.Style, c: dict) -> None:
    """clam marks a chosen box with an X, which reads as "off": draw an empty box and a ticked one instead."""
    n = max(14, px(15))
    element = f"sg{n}{c['bg'][1:]}.indicator"
    if element not in s.element_names():
        off, on = (tk.PhotoImage(master=root, name=f"{element}.{k}", width=n + 6, height=n) for k in ("off", "on"))
        off.put(c["muted"], to=(0, 0, n, n))
        off.put(c["field"], to=(1, 1, n - 1, n - 1))
        on.put(c["accent"], to=(0, 0, n, n))
        points = [(.20, .50), (.42, .72), (.80, .28)]
        thick = max(2, n // 7)
        for (x0, y0), (x1, y1) in zip(points, points[1:]):
            for i in range(n + 1):
                x, y = int((x0 + (x1 - x0) * i / n) * n), int((y0 + (y1 - y0) * i / n) * n)
                on.put(c["on_accent"], to=(x, y - thick // 2, x + thick, y - thick // 2 + thick))
        s.element_create(element, "image", off, ("selected", on), sticky="w")
        root.__dict__.setdefault("_ticks", []).extend((off, on))  # Tk drops an image nobody holds
    for kind in ("", "Card.", "Panel."):
        s.layout(kind + "TCheckbutton", [("Checkbutton.padding", {"sticky": "nswe", "children": [
            (element, {"side": "left", "sticky": ""}),
            ("Checkbutton.focus", {"side": "left", "sticky": "w", "children": [
                ("Checkbutton.label", {"sticky": "nswe"})]})]})])


def apply(root: tk.Tk, appearance: str) -> dict:
    """Configure every ttk style once; returns the palette."""
    c = COLORS["light" if appearance == "light" else "dark"]
    fams = set(tkfont.families(root))
    family = next((f for f in ("Segoe UI", "DejaVu Sans", "Helvetica") if f in fams), "TkDefaultFont")
    for name, size, weight in (("SG", 10, "normal"), ("SGBold", 10, "bold"), ("SGSmall", 9, "normal"),
                               ("SGTitle", 14, "bold"), ("SGHead", 11, "bold")):
        # made with Tcl directly: a tkinter Font object would delete the font when garbage collected
        root.tk.call("font", "configure" if name in tkfont.names(root) else "create", name,
                     "-family", family, "-size", size, "-weight", weight)
    row = tkfont.nametofont("SG", root).metrics("linespace") + 8
    global SCALE  # pixel sizes must grow with the text (Windows display scaling and the size setting)
    SCALE = max(1.0, float(root.tk.call("tk", "scaling")) * 72 / 96)

    s = ttk.Style(root)
    s.theme_use("clam")
    s.configure(".", background=c["bg"], foreground=c["text"], font="SG", bordercolor=c["line"],
                lightcolor=c["card"], darkcolor=c["card"], troughcolor=c["panel"], focuscolor=c["accent"],
                fieldbackground=c["field"], insertcolor=c["text"], selectbackground=c["select"],
                selectforeground=c["text"])
    for kind, bg in (("", c["bg"]), ("Card.", c["card"]), ("Panel.", c["panel"])):
        s.configure(kind + "TFrame", background=bg)
        s.configure(kind + "TLabel", background=bg)
        s.configure(kind + "Muted.TLabel", background=bg, foreground=c["muted"], font="SGSmall")
        s.configure(kind + "Warn.TLabel", background=bg, foreground=c["warn"], font="SGBold")
        s.configure(kind + "Head.TLabel", background=bg, font="SGHead")
        s.configure(kind + "TCheckbutton", background=bg)
        s.map(kind + "TCheckbutton", background=[("active", bg)])
        s.configure(kind + "TRadiobutton", background=bg, indicatorbackground=c["field"])
        s.map(kind + "TRadiobutton", background=[("active", bg)], indicatorbackground=[("selected", c["accent"])])
    _tick_box(root, s, c)
    s.configure("Title.TLabel", font="SGTitle")
    s.configure("Card.TFrame", bordercolor=c["line"], borderwidth=1, relief="solid")
    s.configure("TButton", background=c["panel"], padding=(10, 4), anchor="center", borderwidth=1, relief="flat")
    s.map("TButton", background=[("disabled", c["bg"]), ("pressed", c["select"]), ("active", c["line"])],
          foreground=[("disabled", c["muted"])])
    s.configure("Accent.TButton", background=c["accent"], foreground=c["on_accent"], font="SGBold",
                bordercolor=c["accent"], lightcolor=c["accent"], darkcolor=c["accent"])
    s.map("Accent.TButton", background=[("disabled", c["line"]), ("active", c["select"])],
          foreground=[("disabled", c["muted"]), ("active", c["text"])])
    s.configure("Nav.TButton", background=c["panel"], bordercolor=c["panel"], lightcolor=c["panel"],
                darkcolor=c["panel"], anchor="w", padding=(12, 8))
    s.configure("NavOn.TButton", background=c["select"], bordercolor=c["select"], lightcolor=c["select"],
                darkcolor=c["select"], anchor="w", padding=(12, 8), font="SGBold")
    s.map("NavOn.TButton", background=[("active", c["select"])])
    for w in ("TEntry", "TCombobox", "TSpinbox"):
        s.configure(w, fieldbackground=c["field"], foreground=c["text"], padding=3, arrowcolor=c["text"],
                    background=c["panel"])
    s.map("TCombobox", fieldbackground=[("readonly", c["field"])], selectbackground=[("readonly", c["field"])],
          selectforeground=[("readonly", c["text"])], background=[("active", c["line"]), ("pressed", c["line"])])
    s.configure("Treeview", background=c["card"], fieldbackground=c["card"], foreground=c["text"], rowheight=row,
                borderwidth=0)
    s.map("Treeview", background=[("selected", c["select"])], foreground=[("selected", c["text"])])
    s.configure("Treeview.Heading", background=c["panel"], foreground=c["text"], font="SGBold", relief="flat",
                padding=(4, 3))
    s.map("Treeview.Heading", background=[("active", c["line"])])
    for o in ("Vertical", "Horizontal"):
        s.configure(o + ".TScrollbar", background=c["line"], troughcolor=c["bg"], arrowcolor=c["muted"],
                    bordercolor=c["bg"], lightcolor=c["line"], darkcolor=c["line"])
        s.map(o + ".TScrollbar", background=[("disabled", c["bg"]), ("active", c["muted"])],
              arrowcolor=[("disabled", c["bg"])])
    s.configure("TProgressbar", background=c["accent"], troughcolor=c["panel"], thickness=6)
    root.configure(background=c["bg"])
    for opt, val in (("background", c["field"]), ("foreground", c["text"]), ("selectBackground", c["select"]),
                     ("selectForeground", c["text"]), ("font", "SG")):
        root.option_add(f"*TCombobox*Listbox.{opt}", val)
    return c


def wrap(label: ttk.Label) -> ttk.Label:
    """Keep a label's text wrapped to its real width, so nothing is cut off."""
    label.bind("<Configure>", lambda e: label.configure(wraplength=max(80, e.width - 4)), add="+")
    return label


def text_box(parent, c: dict, height: int, **kw) -> tk.Text:
    return tk.Text(parent, height=height, width=20, wrap="word", font="SG", background=c["field"],
                   foreground=c["text"], insertbackground=c["text"], relief="flat", highlightthickness=1,
                   highlightbackground=c["line"], highlightcolor=c["accent"], padx=8, pady=6, **kw)


def set_text(box: tk.Text, text: str) -> None:
    state = str(box.cget("state"))
    box.configure(state="normal")
    box.delete("1.0", "end")
    box.insert("1.0", text)
    box.configure(state=state)


class ScrollFrame(ttk.Frame):
    """A frame that scrolls vertically; put widgets into .body."""

    def __init__(self, parent, bg: str):
        super().__init__(parent)
        self.canvas = tk.Canvas(self, highlightthickness=0, background=bg, width=10, height=10, yscrollincrement=20)
        bar = ttk.Scrollbar(self, orient="vertical", command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=bar.set)
        bar.pack(side="right", fill="y")
        self.canvas.pack(side="left", fill="both", expand=True)
        self.body = ttk.Frame(self.canvas)
        win = self.canvas.create_window(0, 0, anchor="nw", window=self.body)
        self.body.bind("<Configure>", lambda e: self.canvas.configure(scrollregion=(0, 0, e.width, e.height)))
        self.canvas.bind("<Configure>", lambda e: self.canvas.itemconfigure(win, width=e.width))

    def scroll(self, steps: int) -> None:
        if self.body.winfo_reqheight() > self.canvas.winfo_height():
            self.canvas.yview_scroll(steps * 2, "units")


def bind_wheel(root: tk.Tk) -> None:
    def on_wheel(e):
        steps = -1 if getattr(e, "num", 0) == 4 or getattr(e, "delta", 0) > 0 else 1
        try:
            w = root.winfo_containing(e.x_root, e.y_root)
        except (KeyError, tk.TclError):  # a combobox drop-down list
            return
        if isinstance(w, (ttk.Treeview, tk.Text)) and w.yview() != (0.0, 1.0):
            return  # it scrolls itself
        while w is not None and not isinstance(w, ScrollFrame):
            w = w.master
        if w is not None:
            w.scroll(steps)

    for seq in ("<MouseWheel>", "<Button-4>", "<Button-5>"):
        root.bind_all(seq, on_wheel)


def _auto(bar: ttk.Scrollbar):
    """Show a list's scroll bar only when there is something to scroll."""
    def set_(lo, hi):
        if float(lo) <= 0 and float(hi) >= 1:
            bar.grid_remove()
        else:
            bar.grid()
        bar.set(lo, hi)
    return set_


def tree(parent, cols: list[tuple], height: int = 10, show: str = "headings", xscroll: bool = False) -> ttk.Treeview:
    """A list in its own frame (grid/pack `.master`). cols: (key, title, width, anchor='w', stretch=True);
    with show='tree headings' the first entry is the tree column."""
    box = ttk.Frame(parent)
    names = [c[0] for c in cols]
    first = cols[0] if "tree" in show else None
    t = ttk.Treeview(box, columns=names[1:] if first else names, height=height, show=show, selectmode="browse")
    for c in cols:
        key, title, width = c[:3]
        width = px(width)
        cid = "#0" if first and c is first else key
        anchor = c[3] if len(c) > 3 else "w"
        t.heading(cid, text=title, anchor=anchor)
        t.column(cid, width=width, minwidth=min(width, px(60)) if not xscroll else width, anchor=anchor,
                 stretch=c[4] if len(c) > 4 else True)
    if not xscroll:  # narrower than asked for: shrink the stretching columns alike instead of cutting off the last ones
        wanted = {("#0" if first and c is first else c[0]): px(c[2]) for c in cols if len(c) < 5 or c[4]}
        fixed = sum(px(c[2]) for c in cols) - sum(wanted.values())

        def fit(e):
            share = min(1.0, (e.width - 2 - fixed) / sum(wanted.values()))
            if share < 1.0:
                for cid, width in wanted.items():
                    t.column(cid, width=int(width * share), minwidth=20)
        t.bind("<Configure>", fit, add="+")
    box.rowconfigure(0, weight=1)
    box.columnconfigure(0, weight=1)
    t.grid(row=0, column=0, sticky="nsew")
    bar = ttk.Scrollbar(box, orient="vertical", command=t.yview)
    t.configure(yscrollcommand=_auto(bar))
    bar.grid(row=0, column=1, sticky="ns")
    if xscroll:
        hbar = ttk.Scrollbar(box, orient="horizontal", command=t.xview)
        t.configure(xscrollcommand=_auto(hbar))
        hbar.grid(row=1, column=0, sticky="ew")
    return t


def fill(t: ttk.Treeview, rows: list[tuple], parent: str = "") -> None:
    """rows: (iid, values[, text]). Updated in place, so selection and scroll position stay."""
    wanted = {r[0] for r in rows}
    for iid in t.get_children(parent):
        if iid not in wanted:
            t.delete(iid)
    for i, r in enumerate(rows):
        iid, values, text = r[0], r[1], r[2] if len(r) > 2 else ""
        if t.exists(iid):
            t.item(iid, values=values, text=text)
            t.move(iid, parent, i)
        else:
            t.insert(parent, i, iid=iid, values=values, text=text, open=True)
