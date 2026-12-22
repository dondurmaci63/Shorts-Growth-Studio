"""Animated charts on a plain tkinter Canvas (1.5): no extra libraries, light on a weak PC.

Every chart is drawn by a function draw(canvas, progress) so it can grow in smoothly (progress 0 -> 1)
and redraw on resize. Hovering shows the exact value.
"""

from __future__ import annotations

import math
import tkinter as tk

FONT = "Segoe UI"


def _rgb(c: str) -> tuple[int, int, int]:
    c = c.lstrip("#")
    return int(c[0:2], 16), int(c[2:4], 16), int(c[4:6], 16)


def mix(a: str, b: str, k: float) -> str:
    """Colour between a (k=0) and b (k=1)."""
    ra, rb = _rgb(a), _rgb(b)
    return "#%02x%02x%02x" % tuple(int(ra[i] + (rb[i] - ra[i]) * max(0.0, min(1.0, k))) for i in range(3))


def ease(p: float) -> float:
    return 1 - (1 - p) ** 3


class Chart:
    """Holds one canvas + its draw function; animates on new data, redraws on resize."""

    def __init__(self, canvas: tk.Canvas, theme: dict, animate: bool = True):
        self.c = canvas
        self.th = theme
        self.animate = animate
        self.fn = None
        self._job = None
        self._hover = None
        canvas.bind("<Configure>", lambda e: self.redraw())
        canvas.bind("<Motion>", self._motion)
        canvas.bind("<Leave>", lambda e: self._clear_tip())

    def show(self, fn, hover=None) -> None:
        """fn(canvas, w, h, progress) draws; hover(x, y) -> (x, y, text) | None."""
        self.fn, self._hover = fn, hover
        if self._job:
            self.c.after_cancel(self._job)
            self._job = None
        if not self.animate:
            self.redraw(1.0)
            return
        steps = 14

        def step(i=1):
            self.redraw(ease(i / steps))
            if i < steps:
                self._job = self.c.after(16, lambda: step(i + 1))
            else:
                self._job = None
        step()

    def redraw(self, p: float = 1.0) -> None:
        c = self.c
        c.delete("all")
        w, h = c.winfo_width(), c.winfo_height()
        if w < 40 or h < 40 or not self.fn:
            return
        try:
            self.fn(c, w, h, p)
        except Exception as e:  # noqa: BLE001 - a chart must never break the window
            c.create_text(w / 2, h / 2, text=str(e)[:80], fill=self.th["muted"], font=(FONT, 9))

    def _clear_tip(self):
        self.c.delete("tip")

    def _motion(self, e):
        self.c.delete("tip")
        if not self._hover:
            return
        res = self._hover(e.x, e.y)
        if not res:
            return
        x, y, text = res
        c = self.c
        if x is not None:
            c.create_line(x, 8, x, c.winfo_height() - 22, fill=self.th["grid2"], dash=(3, 3), tags="tip")
        tid = c.create_text(0, 0, text=text, fill="#FFFFFF", font=(FONT, 9, "bold"), anchor="nw", tags="tip")
        x0, y0, x1, y1 = c.bbox(tid)
        tw, th = x1 - x0, y1 - y0
        bx = min(max(6, (x or e.x) + 12), c.winfo_width() - tw - 16)
        by = max(6, y - th - 18)
        c.coords(tid, bx + 6, by + 4)
        c.create_rectangle(bx, by, bx + tw + 12, by + th + 8, fill="#111827", outline=self.th["accent"],
                           tags="tip")
        c.tag_raise(tid)


def empty(c, w, h, th, text):
    c.create_text(w / 2, h / 2, text=text, fill=th["muted"], font=(FONT, 11), justify="center", width=w - 40)


def _axis(c, w, h, th, top, pad_l, pad_b, fmt, n=4):
    for i in range(n + 1):
        y = h - pad_b - (h - pad_b - 14) * i / n
        c.create_line(pad_l, y, w - 10, y, fill=th["grid"])
        c.create_text(pad_l - 6, y, text=fmt(top * i / n), fill=th["muted"], font=(FONT, 8), anchor="e")


def nice_top(v: float) -> float:
    if v <= 0:
        return 1
    e = 10 ** math.floor(math.log10(v))
    for m in (1, 2, 2.5, 5, 10):
        if v <= m * e:
            return m * e
    return 10 * e


def area(labels: list[str], series: list[tuple[str, list[float], str]], th: dict, fmt, empty_text: str):
    """Area/line chart (straight lines: the line passes through every real value) for one or more series. Returns (draw, hover)."""
    geo: dict = {}

    def draw(c, w, h, p):
        if not labels or not any(any(v for v in s[1]) for s in series):
            empty(c, w, h, th, empty_text)
            return
        top = nice_top(max(max(s[1]) for s in series))
        pad_l, pad_b = 46, 24
        _axis(c, w, h, th, top, pad_l, pad_b, fmt)
        n = len(labels)
        step = (w - pad_l - 24) / max(n - 1, 1)
        xs = [pad_l + 4 + i * step for i in range(n)]
        geo.update(xs=xs, top=top, h=h, pad_b=pad_b)
        every = max(1, n // 10)
        for i, lab in enumerate(labels):
            if (i % every == 0 and n - 1 - i >= every * 0.7) or i == n - 1:
                c.create_text(xs[i], h - pad_b + 12, text=lab, fill=th["muted"], font=(FONT, 8))
        base = h - pad_b
        for name, vals, color in series:
            pts = [(xs[i], base - (base - 14) * (v / top) * p) for i, v in enumerate(vals)]
            # soft "gradient": three stacked fills from strong to faint
            for k, shrink in ((0.80, 1.0), (0.86, 0.66), (0.92, 0.33)):
                sp = [(x, base - (base - y) * shrink) for x, y in pts]
                c.create_polygon([pad_l + 4, base] + [v for pt in sp for v in pt] + [xs[-1], base],
                                 fill=mix(color, th["bg"], k), outline="")
            c.create_line(*[v for pt in pts for v in pt], fill=color, width=3, capstyle="round", joinstyle="round")
            if n <= 45:
                for x, y in pts:
                    c.create_oval(x - 3, y - 3, x + 3, y + 3, fill=th["bg"], outline=color, width=2)

    def hover(x, y):
        xs = geo.get("xs")
        if not xs:
            return None
        i = min(range(len(xs)), key=lambda k: abs(xs[k] - x))
        text = labels[i] + "\n" + "\n".join(f"{name}: {fmt(vals[i])}" for name, vals, _ in series)
        return xs[i], y, text
    return draw, hover


def bars(labels: list[str], values: list[float], th: dict, fmt, empty_text: str, colors=None,
         horizontal: bool = False, highlight_max: bool = True):
    geo: dict = {}

    def draw(c, w, h, p):
        if not values or not any(values):
            empty(c, w, h, th, empty_text)
            return
        top = nice_top(max(values))
        cols = colors or [th["accent"]] * len(values)
        mx = max(values)
        rects = []
        if horizontal:
            pad_l = min(220, max(80, int(w * 0.32)))
            bh = (h - 16) / len(values)
            for i, (lab, v) in enumerate(zip(labels, values)):
                y0 = 8 + i * bh + bh * 0.18
                y1 = 8 + (i + 1) * bh - bh * 0.18
                x1 = pad_l + (w - pad_l - 70) * (v / top) * p
                col = cols[i % len(cols)]
                c.create_rectangle(pad_l, y0, w - 70, y1, fill=th["grid"], outline="")
                c.create_rectangle(pad_l, y0, max(pad_l + 3, x1), y1, fill=col, outline="")
                c.create_text(pad_l - 8, (y0 + y1) / 2, text=lab[:34], fill=th["fg"], font=(FONT, 9), anchor="e")
                c.create_text(x1 + 8, (y0 + y1) / 2, text=fmt(v), fill=th["muted"], font=(FONT, 9, "bold"), anchor="w")
                rects.append((pad_l, y0, w, y1, i))
        else:
            pad_l, pad_b = 46, 24
            _axis(c, w, h, th, top, pad_l, pad_b, fmt)
            bw = (w - pad_l - 12) / len(values)
            every = max(1, len(values) // 12)
            for i, (lab, v) in enumerate(zip(labels, values)):
                x0, x1 = pad_l + 4 + i * bw + bw * 0.18, pad_l + 4 + (i + 1) * bw - bw * 0.18
                base = h - pad_b
                y0 = base - (base - 14) * (v / top) * p
                col = cols[i % len(cols)]
                if highlight_max and v == mx and len(values) > 3:
                    col = th.get("accent2", col)
                c.create_rectangle(x0, y0, x1, base, fill=col, outline="")
                c.create_rectangle(x0, y0, x1, min(base, y0 + 4), fill=mix(col, "#FFFFFF", 0.35), outline="")
                if i % every == 0:
                    c.create_text((x0 + x1) / 2, base + 12, text=lab, fill=th["muted"], font=(FONT, 8))
                rects.append((x0, 0, x1, h, i))
        geo["rects"] = rects

    def hover(x, y):
        for x0, y0, x1, y1, i in geo.get("rects", []):
            if x0 <= x <= x1 and y0 <= y <= y1:
                return None, y, f"{labels[i]}: {fmt(values[i])}"
        return None
    return draw, hover


def heatmap(rows: list[str], cols: list[str], matrix: list[list[float | None]], th: dict, fmt, empty_text: str):
    geo: dict = {}

    def draw(c, w, h, p):
        vals = [v for r in matrix for v in r if v]
        if not vals:
            empty(c, w, h, th, empty_text)
            return
        mx = max(vals)
        pad_l, pad_t = 44, 18
        cw = (w - pad_l - 8) / len(cols)
        ch = (h - pad_t - 6) / len(rows)
        cells = []
        for j, lab in enumerate(cols):
            if j % 3 == 0:
                c.create_text(pad_l + j * cw + cw / 2, 8, text=lab, fill=th["muted"], font=(FONT, 8))
        for i, lab in enumerate(rows):
            c.create_text(pad_l - 6, pad_t + i * ch + ch / 2, text=lab, fill=th["muted"], font=(FONT, 9), anchor="e")
            for j, v in enumerate(matrix[i]):
                k = (v or 0) / mx * p
                col = th["grid"] if not v else mix(mix(th["accent"], th["bg"], 0.75), th["accent2"], k)
                x0, y0 = pad_l + j * cw + 1.5, pad_t + i * ch + 1.5
                c.create_rectangle(x0, y0, x0 + cw - 3, y0 + ch - 3, fill=col, outline="")
                cells.append((x0, y0, x0 + cw, y0 + ch, i, j))
        geo["cells"] = cells

    def hover(x, y):
        for x0, y0, x1, y1, i, j in geo.get("cells", []):
            if x0 <= x <= x1 and y0 <= y <= y1:
                v = matrix[i][j]
                return None, y, f"{rows[i]} {cols[j]}: {fmt(v) if v else '–'}"
        return None
    return draw, hover


def donut(parts: list[tuple[str, float, str]], th: dict, center: str, empty_text: str):
    geo: dict = {}

    def draw(c, w, h, p):
        total = sum(v for _, v, _ in parts)
        if not total:
            empty(c, w, h, th, empty_text)
            return
        size = min(h - 20, w * 0.5)
        cx, cy = 14 + size / 2, h / 2
        r = size / 2
        start = 90.0
        arcs = []
        for lab, v, col in parts:
            ext = -360 * v / total * p
            if abs(ext) > 0.2:
                c.create_arc(cx - r, cy - r, cx + r, cy + r, start=start, extent=ext, fill=col, outline=th["bg"],
                             width=2)
            arcs.append((start, start + ext, lab, v))
            start += ext
        c.create_oval(cx - r * 0.62, cy - r * 0.62, cx + r * 0.62, cy + r * 0.62, fill=th["bg"], outline="")
        c.create_text(cx, cy, text=center, fill=th["fg"], font=(FONT, 14, "bold"))
        lx, ly = cx + r + 18, max(12, cy - len(parts) * 11)
        for lab, v, col in parts:
            c.create_rectangle(lx, ly - 5, lx + 10, ly + 5, fill=col, outline="")
            c.create_text(lx + 16, ly, text=f"{lab}  {round(100 * v / total)}%", fill=th["fg"], font=(FONT, 9),
                          anchor="w")
            ly += 22
        geo.update(cx=cx, cy=cy, r=r, arcs=arcs, total=total)

    def hover(x, y):
        if not geo:
            return None
        dx, dy = x - geo["cx"], geo["cy"] - y
        if math.hypot(dx, dy) > geo["r"] or math.hypot(dx, dy) < geo["r"] * 0.62:
            return None
        frac = ((90 - math.degrees(math.atan2(dy, dx))) % 360) / 360  # clockwise from the top
        acc = 0.0
        for _a0, _a1, lab, v in geo["arcs"]:
            acc += v / geo["total"]
            if frac <= acc:
                return None, y, f"{lab}: {v:g} ({round(100 * v / geo['total'])}%)"
        return None
    return draw, hover


def scatter(points: list[tuple[float, float, str]], th: dict, xlab: str, ylab: str, fx, fy, empty_text: str):
    geo: dict = {}

    def draw(c, w, h, p):
        if len(points) < 2:
            empty(c, w, h, th, empty_text)
            return
        pad_l, pad_b = 46, 30
        mx_x = nice_top(max(x for x, _, _ in points))
        mx_y = nice_top(max(y for _, y, _ in points))
        _axis(c, w, h, th, mx_y, pad_l, pad_b, fy)
        c.create_text(w - 12, h - 8, text=xlab + " →", fill=th["muted"], font=(FONT, 8), anchor="e")
        c.create_text(pad_l + 4, 6, text="↑ " + ylab, fill=th["muted"], font=(FONT, 8), anchor="nw")
        dots = []
        for i, (x, y, lab) in enumerate(points):
            px = pad_l + 6 + (w - pad_l - 22) * x / mx_x
            py = h - pad_b - (h - pad_b - 14) * (y / mx_y) * p
            r = 5
            c.create_oval(px - r, py - r, px + r, py + r, fill=mix(th["accent"], th["accent2"], i / max(len(points), 1)),
                          outline="")
            dots.append((px, py, lab, x, y))
        geo["dots"] = dots

    def hover(x, y):
        best = min(geo.get("dots", []), key=lambda d: math.hypot(d[0] - x, d[1] - y), default=None)
        if best and math.hypot(best[0] - x, best[1] - y) < 14:
            return None, y, f"{best[2][:50]}\n{xlab}: {fx(best[3])} · {ylab}: {fy(best[4])}"
        return None
    return draw, hover


def sparkline(c: tk.Canvas, values: list[float], color: str, bg: str) -> None:
    c.delete("all")
    w, h = int(c.cget("width")), int(c.cget("height"))
    if len(values) < 2 or not any(values):
        c.create_line(2, h - 4, w - 2, h - 4, fill=mix(color, bg, 0.6), width=2)
        return
    mx = max(values) or 1
    pts = [(2 + (w - 4) * i / (len(values) - 1), h - 3 - (h - 6) * v / mx) for i, v in enumerate(values)]
    c.create_polygon([2, h] + [v for pt in pts for v in pt] + [w - 2, h], fill=mix(color, bg, 0.78), outline="",
                     smooth=True)
    c.create_line(*[v for pt in pts for v in pt], fill=color, width=2, smooth=True)
