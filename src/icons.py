"""Lucide-style outline icons drawn straight onto a Tk canvas.

The design calls for the Lucide icon set (24x24 grid, 1.75 stroke, round caps
and joins) with no SVG runtime or extra dependency, so each icon is a small
set of canvas lines, arcs and polygons scaled from the 24px grid.
"""
from __future__ import annotations

import math

STROKE = 1.75


def _pt(cx, cy, s, x, y):
    return (cx - 12 * s + x * s, cy - 12 * s + y * s)


def _line(c, pts, cx, cy, s, color, width, tags):
    coords = []
    for x, y in pts:
        px, py = _pt(cx, cy, s, x, y)
        coords.extend((px, py))
    return c.create_line(*coords, fill=color, width=width, capstyle="round",
                         joinstyle="round", tags=tags)


def _poly(c, pts, cx, cy, s, color, width, tags, smooth=False, fill=""):
    coords = []
    for x, y in pts:
        px, py = _pt(cx, cy, s, x, y)
        coords.extend((px, py))
    return c.create_polygon(coords, smooth=smooth, splinesteps=12,
                            outline=color, fill=fill, width=width,
                            joinstyle="round", tags=tags)


def _oval(c, x, y, r, cx, cy, s, color, width, tags, fill=""):
    x1, y1 = _pt(cx, cy, s, x - r, y - r)
    x2, y2 = _pt(cx, cy, s, x + r, y + r)
    return c.create_oval(x1, y1, x2, y2, outline=color, width=width,
                         fill=fill, tags=tags)


def _arc(c, x, y, r, start, extent, cx, cy, s, color, width, tags):
    x1, y1 = _pt(cx, cy, s, x - r, y - r)
    x2, y2 = _pt(cx, cy, s, x + r, y + r)
    return c.create_arc(x1, y1, x2, y2, start=start, extent=extent, style="arc",
                        outline=color, width=width, tags=tags)


def _moon_pts():
    """Crescent polygon: outer arc of r=9 around (12,12), then inner arc back."""
    outer = []
    for step in range(0, 25):
        angle = math.radians(55 + step * (250 / 24))
        outer.append((12 + 9 * math.cos(angle), 12 - 9 * math.sin(angle)))
    inner = []
    for step in range(0, 21):
        angle = math.radians(305 - step * (250 / 20))
        inner.append((15.2 + 7.0 * math.cos(angle), 8.8 - 7.0 * math.sin(angle)))
    return outer + inner


_CLOUD = [
    (7, 18), (5, 18), (3.6, 16.6), (3.2, 14.4), (4.1, 12.2), (5.8, 10.8),
    (6.6, 8.4), (8.5, 6.5), (11, 6.2), (13.3, 7.2), (14.6, 9.2), (16.5, 9.4),
    (18.4, 10.6), (19.4, 12.8), (19, 15.2), (17.5, 17.2), (15.4, 18), (7, 18),
]


def draw_icon(canvas, name, cx, cy, size, color, width=None, tags=None):
    """Draw icon ``name`` centred on (cx, cy) inside a ``size`` px square."""
    s = size / 24.0
    stroke = width if width is not None else max(1.5, size * (STROKE / 24.0) * 1.18)
    t = tuple(tags) if tags else ()
    many = ("icon",) + t

    if name == "file-text":
        _poly(canvas, [(7, 2.5), (14.5, 2.5), (19.5, 7.5), (19.5, 19), (18, 21.5),
                       (6, 21.5), (4.5, 19), (4.5, 5), (6, 2.5)], cx, cy, s, color,
              stroke, many)
        _line(canvas, [(14.5, 2.5), (14.5, 7.5), (19.5, 7.5)], cx, cy, s, color, stroke, many)
        _line(canvas, [(8.5, 13), (15.5, 13)], cx, cy, s, color, stroke, many)
        _line(canvas, [(8.5, 17), (15.5, 17)], cx, cy, s, color, stroke, many)
        _line(canvas, [(8.5, 9.2), (10.5, 9.2)], cx, cy, s, color, stroke, many)
    elif name == "briefcase":
        _poly(canvas, [(4.5, 7.5), (19.5, 7.5), (21, 9), (21, 19.5), (19.5, 21),
                       (4.5, 21), (3, 19.5), (3, 9), (4.5, 7.5)], cx, cy, s, color,
              stroke, many)
        _line(canvas, [(8.5, 7.5), (8.5, 5.5), (10, 4), (14, 4), (15.5, 5.5),
                       (15.5, 7.5)], cx, cy, s, color, stroke, many)
        _line(canvas, [(3, 12.5), (21, 12.5)], cx, cy, s, color, stroke, many)
    elif name == "clipboard-check":
        _line(canvas, [(9, 4.5), (5.5, 4.5), (4, 6), (4, 19.5), (5.5, 21), (18.5, 21),
                       (20, 19.5), (20, 6), (18.5, 4.5), (15, 4.5)], cx, cy, s, color,
              stroke, many)
        _poly(canvas, [(9, 2.5), (15, 2.5), (15, 6.5), (9, 6.5)], cx, cy, s, color,
              stroke, many)
        _line(canvas, [(9, 14), (11.2, 16.2), (15.2, 11.4)], cx, cy, s, color, stroke, many)
    elif name == "smartphone":
        _poly(canvas, [(7.5, 2.5), (16.5, 2.5), (18, 4), (18, 20), (16.5, 21.5),
                       (7.5, 21.5), (6, 20), (6, 4), (7.5, 2.5)], cx, cy, s, color,
              stroke, many)
        _line(canvas, [(10.5, 18.2), (13.5, 18.2)], cx, cy, s, color, stroke, many)
    elif name == "log-out":
        _line(canvas, [(9, 21), (5.5, 21), (3.5, 19), (3.5, 5), (5.5, 3), (9, 3)],
              cx, cy, s, color, stroke, many)
        _line(canvas, [(16, 17), (21, 12), (16, 7)], cx, cy, s, color, stroke, many)
        _line(canvas, [(21, 12), (9, 12)], cx, cy, s, color, stroke, many)
    elif name == "sun":
        _oval(canvas, 12, 12, 4, cx, cy, s, color, stroke, many)
        for k in range(8):
            a = math.radians(k * 45)
            _line(canvas, [(12 + 7.4 * math.cos(a), 12 + 7.4 * math.sin(a)),
                           (12 + 10.4 * math.cos(a), 12 + 10.4 * math.sin(a))],
                  cx, cy, s, color, stroke, many)
    elif name == "moon":
        _poly(canvas, _moon_pts(), cx, cy, s, color, max(1.0, stroke * 0.85), many,
              smooth=False, fill=color)
    elif name == "upload-cloud":
        _poly(canvas, _CLOUD, cx, cy, s, color, stroke, many, smooth=True)
        _line(canvas, [(12, 21.2), (12, 12.2)], cx, cy, s, color, stroke, many)
        _line(canvas, [(8.8, 15.2), (12, 12.2), (15.2, 15.2)], cx, cy, s, color,
              stroke, many)
    elif name == "history":
        _arc(canvas, 12, 12.4, 8.6, 170, 290, cx, cy, s, color, stroke, many)
        _line(canvas, [(3.4, 8.2), (3.4, 3.4), (8.2, 3.4)], cx, cy, s, color, stroke, many)
        _line(canvas, [(12, 7.4), (12, 12.4), (15.8, 15)], cx, cy, s, color, stroke, many)
    elif name == "check":
        _line(canvas, [(20, 6.5), (9.2, 17.2), (4, 12)], cx, cy, s, color, stroke, many)
    elif name == "circle-check":
        _oval(canvas, 12, 12, 9, cx, cy, s, color, stroke, many)
        _line(canvas, [(8, 12.2), (11, 15.2), (16, 9.4)], cx, cy, s, color, stroke, many)
    elif name == "arrow-right":
        _line(canvas, [(4.5, 12), (19, 12)], cx, cy, s, color, stroke, many)
        _line(canvas, [(12.5, 5.5), (19, 12), (12.5, 18.5)], cx, cy, s, color, stroke, many)
    elif name == "arrow-left":
        _line(canvas, [(19.5, 12), (5, 12)], cx, cy, s, color, stroke, many)
        _line(canvas, [(11.5, 5.5), (5, 12), (11.5, 18.5)], cx, cy, s, color, stroke, many)
    elif name == "chevron-right":
        _line(canvas, [(9, 5.5), (15.5, 12), (9, 18.5)], cx, cy, s, color, stroke, many)
    elif name == "x":
        _line(canvas, [(6, 6), (18, 18)], cx, cy, s, color, stroke, many)
        _line(canvas, [(18, 6), (6, 18)], cx, cy, s, color, stroke, many)
    elif name == "minimize":
        _line(canvas, [(5, 12), (19, 12)], cx, cy, s, color, stroke, many)
    elif name == "maximize":
        _poly(canvas, [(5.5, 5.5), (18.5, 5.5), (18.5, 18.5), (5.5, 18.5)], cx, cy, s,
              color, stroke, many)
    elif name == "plus":
        _line(canvas, [(12, 5), (12, 19)], cx, cy, s, color, stroke, many)
        _line(canvas, [(5, 12), (19, 12)], cx, cy, s, color, stroke, many)
    else:
        _oval(canvas, 12, 12, 8, cx, cy, s, color, stroke, many)
