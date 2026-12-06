# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (c) 2026 J. Lynch. See LICENSE.
"""The theme frames round the main window (v0.1.43), the same as SDS100 Monitor's: LCARS / Starship console,
CRT, LCD, Neon, Punk, Radar, Field radio, Nixie, Vintage receiver and Glass cockpit.

Everything from the "LCARS frame" section down is SDS100 Monitor's own frame code, copied by
make_app_frames.py (only the shortcut labels and the title differ), so a frame fixed in one program is fixed the
same way in the other. ManagerFrame at the end connects it to SDS-Manager's window.
"""
import math
import re
import time
from datetime import datetime
from pathlib import Path

from PyQt6.QtCore import QPointF, QRect, QRectF, Qt, QTimer
from PyQt6.QtGui import (QBrush, QColor, QFont, QFontDatabase, QFontMetricsF, QLinearGradient, QPainter,
                         QPainterPath, QPen, QPolygonF, QRegion)
from PyQt6.QtWidgets import QWidget

import app_theme
from app_theme import (AVIATION, CRT_PALETTES, FIELD, FIELD_COYOTE, FRAME_MODES, LCARS, LCD, NEON, NIXIE, PUNK,
                       RADAR, THEME_MODES, VINTAGE, field_palette, frame_style)


class _CurrentTheme:
    """THEME in the copied code: always the theme in use now (app_theme.THEME is replaced on every change)."""

    def __getattr__(self, name):
        return getattr(app_theme.THEME, name)


THEME = _CurrentTheme()


def th(css):
    return app_theme.th(css)


def mono_font():
    f = QFont("Monospace")
    f.setStyleHint(QFont.StyleHint.TypeWriter)
    return f


# ---- LCARS frame (v1.2.2) -------------------------------------------------------------------------------------
#
# In the LCARS theme the main window gets a starship-console frame: an elbow and bar across the top with the
# title, a column of blocks down the left (link status, shortcuts to Waterfall, Scanner Screen, Analyze and
# Settings, and a clock with the day's count), and an elbow and bar along the bottom. The frame lies behind the
# docks, in window margins of its own, so nothing in the window is covered or squeezed; dialogs and other windows
# only take the colours. lcars_frame_layout() does all the measuring (tested without Qt); LcarsFrame draws it.

LCARS_FONTS = ("Antonio", "Oswald", "Bebas Neue", "Roboto Condensed", "Liberation Sans Narrow",
               "DejaVu Sans Condensed", "Ubuntu Condensed")
# v1.2.3: fonts for the other framed themes, first installed wins.
FRAME_FONTS = {"lcars": LCARS_FONTS,
               "crt": ("VT323", "IBM Plex Mono", "Share Tech Mono", "Terminus", "DejaVu Sans Mono", "Liberation Mono"),
               "lcd": ("SDS Segment", "DSEG14 Classic", "Share Tech Mono", "IBM Plex Mono", "DejaVu Sans Mono"),
               "neon": ("Orbitron", "Audiowide", "Michroma", "Exo 2", "Liberation Sans Narrow", "DejaVu Sans Condensed"),
               "punk": ("Share Tech Mono", "OCR A Extended", "OCR-A", "Orbitron", "DejaVu Sans Mono"),
               "radar": ("Share Tech Mono", "IBM Plex Mono", "DejaVu Sans Mono"),
               "field": ("Stardos Stencil", "Allerta Stencil", "Black Ops One", "DejaVu Sans Condensed"),
               "nixie": ("Nixie One", "Josefin Sans", "DejaVu Sans"),
               "vintage": ("Playfair Display", "Libre Baskerville", "DejaVu Serif"),
               "aviation": ("B612", "B612 Mono", "DejaVu Sans Condensed")}
LCD_DIGIT_FONTS = ("SDS Segment", "DSEG7 Classic", "DSEG7 Classic Mini", "DSEG14 Classic")
# v1.2.4: fonts that come with the program (fonts/ beside it), registered with Qt the first time a theme needs them.
BUNDLED_FONTS = ("SDSSegment.ttf",)
_bundled_loaded = []


def ensure_bundled_fonts():
    """Make the program's own fonts (SDS Segment: an LCD segment font) available to Qt, once."""
    if _bundled_loaded:
        return
    _bundled_loaded.append(True)
    folder = Path(__file__).resolve().parent / "fonts"
    for name in BUNDLED_FONTS:
        if (folder / name).exists():
            try:
                QFontDatabase.addApplicationFont(str(folder / name))
            except Exception:
                pass
LCARS_SIDE_BLOCKS = (            # id, label, colour, what it does
    ("link", "LINK", "orange", "The scanner: ONLINE when its card is connected, OFFLINE when it isn't"),
    ("waterfall", "LISTS", "periwinkle", "Edit the Favorites List (Favorites → Edit Favorites List…)"),
    ("screen", "KEYS", "lilac", "Keys & Tags (Favorites → Keys & Tags…)"),
    ("analyze", "EXPORT", "tan", "Export to Scanner (File → Export to Scanner…)"),
    ("settings", "SETTINGS", "peach", "Open Settings"),
)
LCARS_DROP_ORDER = ("analyze", "screen", "waterfall", "settings", "link")   # first to go in a short window


def _lcars_arc(cx, cy, r, a0, a1, steps=14):
    """Points on a circle from angle a0 to a1 (degrees, anticlockwise on screen, 0 = right)."""
    return [(cx + r * math.cos(math.radians(a0 + (a1 - a0) * i / steps)),
             cy - r * math.sin(math.radians(a0 + (a1 - a0) * i / steps))) for i in range(steps + 1)]


def _lcars_rect(x, y, w, h):
    return [(x, y), (x + w, y), (x + w, y + h), (x, y + h)]


def _lcars_cap(x, y, w, h):
    """A bar end with a round right end."""
    r = h / 2
    return [(x, y), (x + w - r, y)] + _lcars_arc(x + w - r, y + r, r, 90, -90) + [(x, y + h)]


def lcars_metrics(scale=1.0, style="lcars"):
    s = scale
    m = {"edge": 6, "side": round(112 * s), "top_bar": round(26 * s), "bottom_bar": round(18 * s),
         "top_elbow": round(66 * s), "bottom_elbow": round(50 * s), "inner": round(16 * s),
         "gap": max(3, round(4 * s)), "block": round(40 * s), "cap": round(34 * s),
         "label_px": max(9, round(14 * s)), "code_px": max(7, round(10 * s)), "line_px": max(8, round(12 * s)),
         "title_px": round(28 * s), "space": round(10 * s)}
    m["outer"] = min(round(42 * s), m["side"], m["top_elbow"])
    m["outer_bottom"] = min(round(34 * s), m["side"], m["bottom_elbow"])
    return m


def lcars_margins(scale=1.0, style="lcars"):
    """Window margins (left, top, right, bottom) the frame needs."""
    m = lcars_metrics(scale, style)
    return (m["edge"] + m["side"] + m["space"], m["edge"] + m["top_bar"] + round(8 * scale),
            m["edge"], m["edge"] + m["bottom_bar"] + round(8 * scale))


def lcars_frame_layout(width, height, scale=1.0, title="SDS-MANAGER", readout=(), link="OFFLINE",
                       text_width=None, style="lcars"):
    """Everything the frame draws, in window coordinates.

    Returns {"margins", "shapes": [{"id", "pts", "colour", "label", "code", "rect", "tip"}],
    "texts": [{"rect", "text", "colour", "px", "align"}], "mask": [(x, y, w, h)]}. Colours are LCARS names.
    Blocks that don't fit a short window are left out (never squashed); `readout` lines likewise."""
    m = lcars_metrics(scale, style)
    text_width = text_width or (lambda text, px: 0.48 * px * len(text))
    e, sw, g = m["edge"], m["side"], m["gap"]
    x1, yb = width - e, height - e
    shapes, texts = [], []

    def shape(pts, colour, id_=None, label="", code="", rect=None, tip="", mask=None):
        rect = rect or _bbox(pts)
        shapes.append({"id": id_, "pts": pts, "colour": colour, "label": label, "code": code,
                       "rect": rect, "tip": tip, "mask": mask or [rect]})

    # Top: elbow, a short lilac bar, a long bar, the title in a black gap, a round end.
    tb, eh, r, ro = m["top_bar"], m["top_elbow"], m["inner"], m["outer"]
    xe = min(e + sw + round(120 * scale), x1 - m["cap"] - g)
    shape([(e, e + eh)] + _lcars_arc(e + ro, e + ro, ro, 180, 90) + [(xe, e), (xe, e + tb)]
          + _lcars_arc(e + sw + r, e + tb + r, r, 90, 180) + [(e + sw, e + eh)], "orange",
          mask=[(e, e, sw, eh), (e, e, xe - e, tb), (e + sw, e + tb, r, r)])
    cap_x = x1 - m["cap"]
    title_w = text_width(title, m["title_px"]) + 2 * round(8 * scale)
    title_x = cap_x - g - title_w
    short = round(70 * scale)
    x = xe + g
    if title_x - (x + short + g) >= round(24 * scale):
        shape(_lcars_rect(x, e, short, tb), "lilac")
        x += short + g
    if title_x - x >= round(24 * scale):
        shape(_lcars_rect(x, e, title_x - g - x, tb), "peach")
        texts.append({"rect": (title_x, e - round(3 * scale), title_w, tb + round(6 * scale)), "text": title,
                      "colour": "orange", "px": m["title_px"], "align": "center"})
    elif cap_x - g - x >= round(12 * scale):
        shape(_lcars_rect(x, e, cap_x - g - x, tb), "peach")
    if cap_x > xe + g:
        shape(_lcars_cap(cap_x, e, m["cap"], tb), "orange")

    # Bottom: elbow, a long bar, a round end.
    bb, ebh, rb = m["bottom_bar"], m["bottom_elbow"], m["outer_bottom"]
    xe2 = min(e + sw + round(90 * scale), x1 - m["cap"] - g)
    shape([(e, yb - ebh)] + _lcars_arc(e + rb, yb - rb, rb, 180, 270) + [(xe2, yb), (xe2, yb - bb)]
          + _lcars_arc(e + sw + r, yb - bb - r, r, 270, 180) + [(e + sw, yb - ebh)], "lilac",
          mask=[(e, yb - ebh, sw, ebh), (e, yb - bb, xe2 - e, bb), (e + sw, yb - bb - r, r, r)])
    if cap_x - g - (xe2 + g) >= round(12 * scale):
        shape(_lcars_rect(xe2 + g, yb - bb, cap_x - g - xe2 - g, bb), "tan")
    if cap_x > xe2 + g:
        shape(_lcars_cap(cap_x, yb - bb, m["cap"], bb), "periwinkle")

    # Left: the blocks between the elbows, then a filler block with the readout lines.
    top, bottom = e + eh + g, yb - ebh - g
    blocks = list(LCARS_SIDE_BLOCKS)
    lines = list(readout)
    pad = round(5 * scale)
    line_h = round(m["line_px"] * 1.3)

    def needed():
        filler = max(round(18 * scale), len(lines) * line_h + 2 * pad)
        return len(blocks) * (m["block"] + g) + filler

    while needed() > bottom - top and lines:
        lines.pop()
    for drop in LCARS_DROP_ORDER:
        if needed() <= bottom - top:
            break
        blocks = [b for b in blocks if b[0] != drop]
    y = top
    for n, (id_, label, colour, tip) in enumerate(blocks, 1):
        if id_ == "link":
            label = link
            colour = {"OFFLINE": "red", "RECEIVING": "gold"}.get(link, "orange")
        shape(_lcars_rect(e, y, sw, m["block"]), colour, id_, label, f"{n:02d}", (e, y, sw, m["block"]), tip)
        y += m["block"] + g
    if bottom - y >= round(18 * scale):
        shape(_lcars_rect(e, y, sw, bottom - y), "blue", "readout", "", "", (e, y, sw, bottom - y))
        ly = bottom - pad - len(lines) * line_h
        for line in lines:
            texts.append({"rect": (e + pad, ly, sw - 2 * pad, line_h), "text": line, "colour": "black",
                          "px": m["line_px"], "align": "right"})
            ly += line_h

    mask = [_grow(rect) for s in shapes for rect in s["mask"]]
    mask += [_grow(t["rect"]) for t in texts if t["colour"] == "orange"]
    return {"margins": lcars_margins(scale, style), "shapes": shapes, "texts": texts, "mask": mask}


def _bbox(pts):
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    return (min(xs), min(ys), max(xs) - min(xs), max(ys) - min(ys))


def _grow(rect, by=1):
    x, y, w, h = rect
    return (int(x) - by, int(y) - by, int(math.ceil(w)) + 2 * by, int(math.ceil(h)) + 2 * by)


# ---- v1.2.4: frames of their own for CRT, LCD and Neon (not LCARS-shaped) ---------------------------------
# Each layout returns the same structure as lcars_frame_layout(): margins, shapes (id, kind, pts, colour, label,
# code, rect, tip, mask), texts and mask; the side blocks keep their ids, so clicking works the same everywhere.

def _shape(kind, rect, id_=None, label="", colour="", tip="", pts=None, mask=None, code=""):
    x, y, w, h = rect
    return {"id": id_, "kind": kind, "pts": pts or _lcars_rect(x, y, w, h), "colour": colour, "label": label,
            "code": code, "rect": rect, "tip": tip, "mask": mask if mask is not None else [rect]}


def _round_rect(x, y, w, h, r):
    r = min(r, w / 2, h / 2)
    return (_lcars_arc(x + w - r, y + r, r, 90, 0) + _lcars_arc(x + w - r, y + h - r, r, 0, -90)
            + _lcars_arc(x + r, y + h - r, r, 270, 180) + _lcars_arc(x + r, y + r, r, 180, 90))


def _chamfer(x, y, w, h, c):
    return [(x + c, y), (x + w - c, y), (x + w, y + c), (x + w, y + h - c), (x + w - c, y + h), (x + c, y + h),
            (x, y + h - c), (x, y + c)]


def _border_mask(x, y, w, h, t):
    """Thin strips along a rectangle's edges (the frame's mask for an outline: never the middle)."""
    return [(x - t, y - t, w + 2 * t, 2 * t), (x - t, y + h - t, w + 2 * t, 2 * t),
            (x - t, y - t, 2 * t, h + 2 * t), (x + w - t, y - t, 2 * t, h + 2 * t)]


def _row_blocks(x0, x1, ids, text_width, px, pad, gap, fmt=lambda label: label):
    """Shortcut blocks left to right between x0 and x1, leaving out blocks (LCARS_DROP_ORDER) until they fit."""
    items = [b for b in LCARS_SIDE_BLOCKS if b[0] in ids]
    for drop in (None,) + LCARS_DROP_ORDER:
        if drop:
            items = [b for b in items if b[0] != drop]
        widths = [text_width(fmt(b[1]), px) + 2 * pad for b in items]
        if sum(widths) + gap * max(0, len(widths) - 1) <= x1 - x0:
            break
    out, x = [], x0
    for b, w in zip(items, widths):
        out.append((b, x, w))
        x += w + gap
    return out


def _fit_readout(readout, width, text_width, px, sep="  "):
    lines = list(readout)
    while lines and text_width(sep.join(lines), px) > width:
        lines.pop()
    return sep.join(lines)


def crt_metrics(scale=1.0):
    s = scale
    return {"edge": 6, "pad": round(8 * s), "top": round(24 * s), "keys": round(26 * s), "px": max(9, round(14 * s)),
            "title_px": round(18 * s), "radius": round(18 * s), "space": round(8 * s)}


def lcd_metrics(scale=1.0):
    s = scale
    return {"edge": 6, "pad": 4, "display": round(46 * s), "keys": round(30 * s), "px": max(9, round(15 * s)),
            "title_px": round(26 * s), "digit_px": round(22 * s), "space": round(8 * s)}


def hud_metrics(scale=1.0):
    s = scale
    return {"edge": 6, "header": round(44 * s), "tile_w": round(86 * s), "tile_h": round(50 * s), "gap": round(6 * s),
            "ruler": round(26 * s), "circle": round(28 * s), "px": max(8, round(12 * s)), "code_px": max(7, round(9 * s)),
            "chamfer": round(14 * s), "space": round(8 * s)}


def frame_margins(style, scale=1.0):
    """Window margins (left, top, right, bottom) of a framed theme."""
    if style == "crt":
        m = crt_metrics(scale)
        side = m["edge"] + m["pad"]
        return (side, side + m["top"] + m["space"], side, side + m["keys"] + m["space"])
    if style == "lcd":
        m = lcd_metrics(scale)
        side = m["edge"] + m["pad"]
        return (side, side + m["display"] + m["space"], side, side + m["keys"] + m["space"])
    if style == "neon":
        m = neon_metrics(scale)
        side = m["edge"] + m["space"]
        return (side, m["edge"] + m["banner"] + m["space"], side, m["edge"] + m["grid"] + m["space"])
    if style == "punk":
        m = hud_metrics(scale)
        return (m["edge"] + m["tile_w"] + 2 * m["space"], m["edge"] + m["header"] + m["space"],
                m["edge"] + m["space"], m["edge"] + m["ruler"] + m["space"])
    if style in ("radar", "field", "nixie", "vintage", "aviation"):
        return retro_margins(style, scale)
    return lcars_margins(scale)


def crt_frame_layout(width, height, scale=1.0, title="SDS-MANAGER", readout=(), link="OFFLINE", text_width=None):
    """An old terminal: a rounded screen bezel, a status line across the top (title, [LINK], clock) and a row of
    [KEYS] along the bottom."""
    m = crt_metrics(scale)
    text_width = text_width or (lambda text, px: 0.6 * px * len(text))
    e, pad, px = m["edge"], m["pad"], m["px"]
    x0, x1 = e + pad, width - e - pad
    shapes, texts = [], []
    bezel = (e, e, width - 2 * e, height - 2 * e)
    shapes.append(_shape("bezel", bezel, pts=_round_rect(*bezel, m["radius"]), mask=_border_mask(*bezel, 4)))
    top = e + pad
    title_text = title + "_"
    tw = text_width(title_text, m["title_px"]) + 8
    texts.append({"rect": (x0, top, tw, m["top"]), "text": title_text, "colour": "title", "px": m["title_px"],
                  "align": "left"})
    label = f"[{link}]"
    lw = text_width(label + "M", px) + 14             # v1.2.11: room for the block cursor after it
    if x0 + tw + 12 + lw <= x1:
        shapes.append(_shape("box", (x0 + tw + 12, top + 2, lw, m["top"] - 4), "link", link, "link",
                             LCARS_SIDE_BLOCKS[0][3]))
        rx = x0 + tw + 24 + lw
    else:
        rx = x0 + tw + 12
    text = _fit_readout(readout, x1 - rx, text_width, px)
    if text:
        texts.append({"rect": (rx, top, x1 - rx, m["top"]), "text": text, "colour": "readout", "px": px,
                      "align": "right"})
    ly = top + m["top"] + 3
    shapes.append(_shape("line", (x0, ly, x1 - x0, 1), pts=[(x0, ly), (x1, ly)]))
    ky = height - e - pad - m["keys"]
    shapes.append(_shape("line", (x0, ky - 4, x1 - x0, 1), pts=[(x0, ky - 4), (x1, ky - 4)]))
    for (id_, lab, _c, tip), x, w in _row_blocks(x0, x1, ("waterfall", "screen", "analyze", "settings"), text_width,
                                                  px, 8, 10, lambda l: f"[{l}]"):
        shapes.append(_shape("box", (x, ky, w, m["keys"]), id_, lab, "key", tip))
    mask = [_grow(r) for s in shapes for r in s["mask"]] + [_grow(t["rect"]) for t in texts]
    return {"margins": frame_margins("crt", scale), "shapes": shapes, "texts": texts, "mask": mask}


class TerminalTyper:
    """v1.2.11: the CRT frame's link types out like 80s terminal output: one character per step, a solid block
    cursor while typing, then a blinking one. A new state types out again from the start."""
    STEP_MS = 55                     # one character
    BLINK_STEPS = 10                 # the cursor is on for 10 steps (550 ms), then off for 10

    def __init__(self):
        self.text = ""
        self.shown = 0
        self.steps = 0

    def set_text(self, text):
        """Returns True when the text changed (and typing starts again)."""
        if text == self.text:
            return False
        self.text, self.shown, self.steps = text, 0, 0
        return True

    def typing(self):
        return self.shown < len(self.text)

    def step(self):
        """One timer step; returns True when what's drawn changed."""
        if self.typing():
            self.shown += 1
            return True
        self.steps += 1
        return self.steps % self.BLINK_STEPS == 0

    def visible(self):
        return self.text[:self.shown]

    def cursor_on(self):
        return self.typing() or (self.steps // self.BLINK_STEPS) % 2 == 0


def lcd_frame_layout(width, height, scale=1.0, title="SDS-MANAGER", readout=(), link="OFFLINE", text_width=None):
    """A scanner-style device: a dark case, an LCD display strip across the top (title, link LED, clock) and a row
    of rubber keys along the bottom."""
    m = lcd_metrics(scale)
    text_width = text_width or (lambda text, px: 0.64 * px * len(text))
    e, pad = m["edge"], m["pad"]
    x0, x1 = e + pad, width - e - pad
    shapes, texts = [], []
    display = (x0, e + pad, x1 - x0, m["display"])
    shapes.append(_shape("display", display, pts=_round_rect(*display, 6)))
    dx, dy, dw, dh = display
    tw = text_width(title, m["title_px"]) + 12
    texts.append({"rect": (dx + 12, dy, tw, dh), "text": title, "colour": "ink", "px": m["title_px"],
                  "align": "left"})
    lw = text_width(link, m["px"]) + 30
    lx = dx + 12 + tw + 14
    if lx + lw <= dx + dw - 12:
        shapes.append(_shape("led", (lx, dy + 6, lw, dh - 12), "link", link, "link", LCARS_SIDE_BLOCKS[0][3]))
        rx = lx + lw + 14
    else:
        rx = lx
    text = _fit_readout(readout, dx + dw - 12 - rx, text_width, m["digit_px"])
    if text:
        texts.append({"rect": (rx, dy, dx + dw - 12 - rx, dh), "text": text, "colour": "digits",
                      "px": m["digit_px"], "align": "right"})
    ky = height - e - pad - m["keys"]
    for (id_, lab, _c, tip), x, w in _row_blocks(x0, x1, ("waterfall", "screen", "analyze", "settings"), text_width,
                                                  m["px"], 16, 10):
        shapes.append(_shape("key", (x, ky, w, m["keys"]), id_, lab, "key", tip,
                             pts=_round_rect(x, ky, w, m["keys"], 7)))
    left, top, right, bottom = frame_margins("lcd", scale)
    # The case shows all round the window, so the mask is the margin bands (never the window's contents).
    mask = [(0, 0, width, top), (0, height - bottom, width, bottom), (0, 0, left, height), (width - right, 0, right, height)]
    return {"margins": (left, top, right, bottom), "shapes": shapes, "texts": texts, "mask": mask}


HUD_TILE_COLOURS = {"waterfall": "cyan", "screen": "green", "analyze": "lime", "settings": "blue"}


def hud_frame_layout(width, height, scale=1.0, title="SDS-MANAGER", readout=(), link="OFFLINE", text_width=None):
    """A sci-fi HUD: the title in circled letters, the readout top right, a column of square tiles down the left,
    a chamfered glowing outline round the window's contents and a tick ruler along the bottom."""
    m = hud_metrics(scale)
    text_width = text_width or (lambda text, px: 0.6 * px * len(text))
    e, gap = m["edge"], m["gap"]
    left, top, right, bottom = frame_margins("punk", scale)
    shapes, texts = [], []
    d = m["circle"]
    letters = [c for c in title]
    cw = sum(d + 6 if c != " " else d // 2 for c in letters)
    hy = e + (m["header"] - d) / 2
    if left + cw <= width * 0.62:
        shapes.append(_shape("circles", (left, hy, cw, d), label=title))
        rx = left + cw + 20
    else:
        texts.append({"rect": (left, e, text_width(title, m["px"] + 4) + 8, m["header"]), "text": title,
                      "colour": "title", "px": m["px"] + 4, "align": "left"})
        rx = left + text_width(title, m["px"] + 4) + 24
    text = _fit_readout(readout, width - right - rx, text_width, m["px"], "   ")
    if text:
        texts.append({"rect": (rx, e, width - right - rx, m["header"]), "text": text, "colour": "readout",
                      "px": m["px"], "align": "right"})
    # Tiles down the left, link first; lower ones are left out when the window is short.
    y0, y1 = top, height - bottom
    ids = [b for b in LCARS_SIDE_BLOCKS]
    for drop in (None,) + LCARS_DROP_ORDER:
        if drop:
            ids = [b for b in ids if b[0] != drop]
        if len(ids) * (m["tile_h"] + gap) - gap <= y1 - y0:
            break
    y = y0
    for n, (id_, lab, _c, tip) in enumerate(ids, 1):
        colour = ({"OFFLINE": "red", "RECEIVING": "cyan"}.get(link, "green") if id_ == "link"
                  else HUD_TILE_COLOURS.get(id_, "green"))
        shapes.append(_shape("tile", (e, y, m["tile_w"], m["tile_h"]), id_, link if id_ == "link" else lab, colour,
                             tip, code=f"{n:02d}"))
        y += m["tile_h"] + gap
    box = (left - m["space"] + 2, top - m["space"] + 2, width - right - left + 2 * m["space"] - 4,
           height - bottom - top + 2 * m["space"] - 4)
    shapes.append(_shape("chamfer", box, pts=_chamfer(*box, m["chamfer"]), mask=_border_mask(*box, 4)))
    shapes.append(_shape("ruler", (left, height - e - m["ruler"], width - right - left, m["ruler"])))
    mask = [_grow(r) for s in shapes for r in s["mask"]] + [_grow(t["rect"]) for t in texts]
    return {"margins": (left, top, right, bottom), "shapes": shapes, "texts": texts, "mask": mask}


def neon_metrics(scale=1.0):
    s = scale
    return {"edge": 6, "banner": round(42 * s), "grid": round(44 * s), "pill": round(26 * s), "px": max(9, round(13 * s)),
            "title_px": round(22 * s), "radius": round(12 * s), "space": round(10 * s)}


NEON_PILL_COLOURS = {"waterfall": "cyan", "screen": "purple", "analyze": "yellow", "settings": "orange"}


def neon_frame_layout(width, height, scale=1.0, title="SDS-MANAGER", readout=(), link="OFFLINE", text_width=None):
    """80s synthwave: a rounded sunset banner across the top (title, link pill, clock), a glowing pink outline round
    the window's contents, and a perspective-grid strip along the bottom holding neon pill buttons."""
    m = neon_metrics(scale)
    text_width = text_width or (lambda text, px: 0.62 * px * len(text))
    e = m["edge"]
    left, top, right, bottom = frame_margins("neon", scale)
    shapes, texts = [], []
    banner = (e, e, width - 2 * e, m["banner"])
    shapes.append(_shape("sunset", banner, pts=_round_rect(*banner, m["radius"])))
    bx, by, bw, bh = banner
    tw = text_width(title, m["title_px"]) + 10
    texts.append({"rect": (bx + 16, by, tw, bh), "text": title, "colour": "title", "px": m["title_px"], "align": "left"})
    lw = text_width(link, m["px"]) + 28
    lx = bx + 16 + tw + 14
    ly = by + (bh - m["pill"]) / 2
    if lx + lw <= bx + bw - 16:
        colour = {"OFFLINE": "red", "RECEIVING": "yellow"}.get(link, "cyan")
        shapes.append(_shape("pill", (lx, ly, lw, m["pill"]), "link", link, colour, LCARS_SIDE_BLOCKS[0][3],
                             pts=_round_rect(lx, ly, lw, m["pill"], m["pill"] / 2)))
        rx = lx + lw + 16
    else:
        rx = lx
    text = _fit_readout(readout, bx + bw - 16 - rx, text_width, m["px"], "   ")
    if text:
        texts.append({"rect": (rx, by, bx + bw - 16 - rx, bh), "text": text, "colour": "readout", "px": m["px"],
                      "align": "right"})
    box = (left - 4, top - 4, width - left - right + 8, height - top - bottom + 8)
    shapes.append(_shape("glowbox", box, pts=_round_rect(*box, m["radius"]), mask=_border_mask(*box, 5)))
    grid = (e, height - e - m["grid"], width - 2 * e, m["grid"])
    shapes.append(_shape("grid", grid, pts=_round_rect(*grid, m["radius"])))
    gx, gy, gw, gh = grid
    py = gy + (gh - m["pill"]) / 2
    for (id_, lab, _c, tip), x, w in _row_blocks(gx + 14, gx + gw - 14, ("waterfall", "screen", "analyze", "settings"),
                                                  text_width, m["px"], 16, 12):
        shapes.append(_shape("pill", (x, py, w, m["pill"]), id_, lab, NEON_PILL_COLOURS[id_], tip,
                             pts=_round_rect(x, py, w, m["pill"], m["pill"] / 2)))
    mask = [_grow(r) for s in shapes for r in s["mask"]] + [_grow(t["rect"]) for t in texts]
    return {"margins": (left, top, right, bottom), "shapes": shapes, "texts": texts, "mask": mask}


# ---- v1.2.8: Radar, Field radio, Nixie, Vintage receiver, Glass cockpit frames ----------------------------
SHORTCUT_IDS = ("waterfall", "screen", "analyze", "settings")


def _column_blocks(ids, y0, y1, h, gap):
    """Shortcut blocks top to bottom between y0 and y1, leaving out blocks (LCARS_DROP_ORDER) until they fit."""
    items = [b for b in LCARS_SIDE_BLOCKS if b[0] in ids]
    for drop in (None,) + LCARS_DROP_ORDER:
        if drop:
            items = [b for b in items if b[0] != drop]
        if len(items) * (h + gap) - gap <= y1 - y0:
            break
    return [(b, y0 + n * (h + gap)) for n, b in enumerate(items)]


def radar_metrics(scale=1.0):
    s = scale
    return {"edge": 6, "col": round(150 * s), "header": round(30 * s), "button": round(30 * s), "gap": round(6 * s),
            "px": max(9, round(13 * s)), "title_px": round(18 * s), "space": round(8 * s)}


def field_metrics(scale=1.0):
    s = scale
    return {"top": round(56 * s), "bottom": round(52 * s), "side": round(18 * s), "px": max(9, round(13 * s)),
            "title_px": round(22 * s), "lamp": round(16 * s), "toggle": round(22 * s), "screw": round(10 * s)}


def nixie_metrics(scale=1.0):
    s = scale
    return {"edge": 6, "top": round(66 * s), "bottom": round(42 * s), "tube_w": round(30 * s), "tube_h": round(50 * s),
            "px": max(9, round(13 * s)), "title_px": round(16 * s), "bulb": round(16 * s), "space": round(8 * s)}


def vintage_metrics(scale=1.0):
    s = scale
    return {"side": round(22 * s), "top": round(56 * s), "bottom": round(76 * s), "px": max(9, round(12 * s)),
            "title_px": round(22 * s), "knob": round(34 * s), "dial_min": round(180 * s), "space": round(8 * s)}


def aviation_metrics(scale=1.0):
    s = scale
    return {"edge": 6, "top": round(30 * s), "bottom": round(44 * s), "tape": round(64 * s), "px": max(9, round(13 * s)),
            "title_px": round(16 * s), "space": round(6 * s)}


def retro_margins(style, scale=1.0):
    if style == "radar":
        m = radar_metrics(scale)
        return (m["edge"] + m["col"] + m["space"], m["edge"] + m["header"] + m["space"],
                m["edge"] + m["space"], m["edge"] + m["space"])
    if style == "field":
        m = field_metrics(scale)
        return (m["side"], m["top"], m["side"], m["bottom"])
    if style == "nixie":
        m = nixie_metrics(scale)
        return (m["edge"] + m["space"], m["edge"] + m["top"] + m["space"], m["edge"] + m["space"],
                m["edge"] + m["bottom"] + m["space"])
    if style == "vintage":
        m = vintage_metrics(scale)
        return (m["side"], m["top"], m["side"], m["bottom"])
    m = aviation_metrics(scale)
    return (m["edge"] + m["tape"] + m["space"], m["edge"] + m["top"] + m["space"], m["edge"] + m["space"],
            m["edge"] + m["bottom"] + m["space"])


def _bands(width, height, margins):
    left, top, right, bottom = margins
    return [(0, 0, width, top), (0, height - bottom, width, bottom), (0, 0, left, height),
            (width - right, 0, right, height)]


def _done(style, scale, shapes, texts, mask=None):
    mask = mask if mask is not None else [_grow(r) for s in shapes for r in s["mask"]] + [_grow(t["rect"]) for t in texts]
    return {"margins": retro_margins(style, scale), "shapes": shapes, "texts": texts, "mask": mask}


def radar_frame_layout(width, height, scale=1.0, title="SDS-MANAGER", readout=(), link="OFFLINE", text_width=None,
                       values=None):
    """A radar console: a round scope with a sweep at the top left, the link and shortcuts as buttons under it, the
    title and readout across the top, and a thin outline with corner marks round the window's contents."""
    m = radar_metrics(scale)
    text_width = text_width or (lambda text, px: 0.6 * px * len(text))
    e = m["edge"]
    left, top, right, bottom = retro_margins("radar", scale)
    shapes, texts = [], []
    d = min(m["col"], max(0, height - 2 * e - 2 * (m["button"] + m["gap"])))
    if d >= round(60 * scale):
        shapes.append(_shape("scope", (e, e, m["col"], d)))
        y0 = e + d + m["gap"]
    else:
        y0 = e
    tw = text_width(title, m["title_px"]) + 10
    texts.append({"rect": (left, e, tw, m["header"]), "text": title, "colour": "title", "px": m["title_px"],
                  "align": "left"})
    text = _fit_readout(readout, width - right - left - tw - 16, text_width, m["px"], "   ")
    if text:
        texts.append({"rect": (left + tw + 16, e, width - right - left - tw - 16, m["header"]), "text": text,
                      "colour": "readout", "px": m["px"], "align": "right"})
    ids = ("link",) + SHORTCUT_IDS
    for (id_, lab, _c, tip), y in _column_blocks(ids, y0, height - e, m["button"], m["gap"]):
        label = link if id_ == "link" else lab
        colour = {"OFFLINE": "red", "RECEIVING": "amber"}.get(link, "green") if id_ == "link" else "green"
        shapes.append(_shape("button", (e, y, m["col"], m["button"]), id_, label, colour, tip,
                             pts=_round_rect(e, y, m["col"], m["button"], 4)))
    box = (left - 4, top - 4, width - left - right + 8, height - top - bottom + 8)
    shapes.append(_shape("outline", box, mask=_border_mask(*box, 4)))
    return _done("radar", scale, shapes, texts)


def field_frame_layout(width, height, scale=1.0, title="SDS-MANAGER", readout=(), link="OFFLINE", text_width=None,
                       values=None):
    """A military field radio: an olive metal case with screws in the corners, a stencilled title, a link lamp and
    an amber readout window along the top, and toggle switches along the bottom."""
    m = field_metrics(scale)
    text_width = text_width or (lambda text, px: 0.6 * px * len(text))
    margins = retro_margins("field", scale)
    left, top, right, bottom = margins
    shapes = [_shape("plate", (0, 0, width, height), mask=[])]
    sc = m["screw"]
    for x, y in ((sc / 2 + 2, sc / 2 + 2), (width - sc * 1.5 - 2, sc / 2 + 2), (sc / 2 + 2, height - sc * 1.5 - 2),
                 (width - sc * 1.5 - 2, height - sc * 1.5 - 2)):
        shapes.append(_shape("screw", (x, y, sc, sc), mask=[]))
    texts = []
    x = left + sc
    tw = text_width(title, m["title_px"]) + 10
    texts.append({"rect": (x, 0, tw, top), "text": title, "colour": "title", "px": m["title_px"], "align": "left"})
    x += tw + 18
    lw = m["lamp"] + 10 + text_width(link, m["px"]) + 6
    if x + lw <= width - right - sc:
        shapes.append(_shape("lamp", (x, (top - m["lamp"] - 12) / 2, lw, m["lamp"] + 12), "link", link,
                             {"OFFLINE": "lamp_red", "RECEIVING": "amber"}.get(link, "lamp_green"),
                             LCARS_SIDE_BLOCKS[0][3], mask=[]))
        x += lw + 18
    wx, wy, wh = x, round(10 * scale), top - round(20 * scale)
    ww = width - right - sc - wx
    text = _fit_readout(readout, ww - 20, text_width, m["px"] + 2, "  ")
    if ww >= round(60 * scale):
        shapes.append(_shape("window", (wx, wy, ww, wh), mask=[]))
        if text:
            texts.append({"rect": (wx + 10, wy, ww - 20, wh), "text": text, "colour": "amber", "px": m["px"] + 2,
                          "align": "right"})
    ky = height - bottom + (bottom - m["toggle"] - 10) / 2
    pad = (m["toggle"] + 18) / 2
    for (id_, lab, _c, tip), bx, bw in _row_blocks(left + sc, width - right - sc, SHORTCUT_IDS, text_width, m["px"],
                                                    pad, 16):
        shapes.append(_shape("toggle", (bx, ky, bw, m["toggle"] + 10), id_, lab, "khaki", tip, mask=[]))
    return _done("field", scale, shapes, texts, _bands(width, height, margins))


def nixie_frame_layout(width, height, scale=1.0, title="SDS-MANAGER", readout=(), link="OFFLINE", text_width=None,
                       values=None):
    """Nixie tubes: a dark base across the top with the clock in glowing tubes, the title, a neon link bulb and the
    rest of the readout; a second base along the bottom with the shortcuts as glass capsules."""
    m = nixie_metrics(scale)
    text_width = text_width or (lambda text, px: 0.6 * px * len(text))
    e, sp = m["edge"], m["space"]
    left, top, right, bottom = retro_margins("nixie", scale)
    shapes, texts = [], []
    base = (e, e, width - 2 * e, m["top"])
    shapes.append(_shape("base", base, pts=_round_rect(*base, 8)))
    x = e + 12
    tw = text_width(title, m["title_px"]) + 8
    texts.append({"rect": (x, e, tw, m["top"]), "text": title, "colour": "title", "px": m["title_px"],
                  "align": "left"})
    x += tw + 14
    bw = m["bulb"] + 10 + text_width(link, m["px"]) + 4
    if x + bw <= width - e - 12:
        shapes.append(_shape("bulb", (x, e + (m["top"] - m["bulb"] - 10) / 2, bw, m["bulb"] + 10), "link", link,
                             {"OFFLINE": "red"}.get(link, "orange"), LCARS_SIDE_BLOCKS[0][3]))
        x += bw + 14
    clock = readout[0] if readout else ""
    rest = list(readout[1:])
    tube_space = len(clock) * (m["tube_w"] + 4)
    right_x = width - e - 12
    ty = e + (m["top"] - m["tube_h"]) / 2
    if clock and right_x - tube_space >= x:
        tx = right_x - tube_space
        for ch in clock:
            shapes.append(_shape("tube", (tx, ty, m["tube_w"], m["tube_h"]), label=ch,
                                 pts=_round_rect(tx, ty, m["tube_w"], m["tube_h"], m["tube_w"] / 2)))
            tx += m["tube_w"] + 4
        right_x -= tube_space + 14
    else:
        rest = list(readout)
    text = _fit_readout(rest, right_x - x, text_width, m["px"], "   ")
    if text:
        texts.append({"rect": (x, e, right_x - x, m["top"]), "text": text, "colour": "readout", "px": m["px"],
                      "align": "right"})
    bot = (e, height - e - m["bottom"], width - 2 * e, m["bottom"])
    shapes.append(_shape("base", bot, pts=_round_rect(*bot, 8)))
    ch = m["bottom"] - 14
    for (id_, lab, _c, tip), cx, cw in _row_blocks(e + 12, width - e - 12, SHORTCUT_IDS, text_width, m["px"], 16, 12):
        cy = bot[1] + 7
        shapes.append(_shape("capsule", (cx, cy, cw, ch), id_, lab, "orange", tip,
                             pts=_round_rect(cx, cy, cw, ch, ch / 2)))
    return _done("nixie", scale, shapes, texts)


DIAL_MHZ = (25.0, 1300.0)


def dial_position(mhz, x0, x1):
    """Where a frequency sits on the vintage slide-rule dial (log scale, 25–1300 MHz); None off the dial."""
    lo, hi = DIAL_MHZ
    if not isinstance(mhz, (int, float)) or not lo <= mhz <= hi:
        return None
    return x0 + (x1 - x0) * math.log(mhz / lo) / math.log(hi / lo)


def vintage_frame_layout(width, height, scale=1.0, title="SDS-MANAGER", readout=(), link="OFFLINE",
                         text_width=None, values=None):
    """A vintage receiver: a walnut case, a brass nameplate with the title, a pilot lamp, the readout on the wood,
    a slide-rule dial whose red needle follows the frequency, and brass knobs for the shortcuts."""
    m = vintage_metrics(scale)
    text_width = text_width or (lambda text, px: 0.6 * px * len(text))
    margins = retro_margins("vintage", scale)
    left, top, right, bottom = margins
    shapes = [_shape("wood", (0, 0, width, height), mask=[])]
    texts = []
    tw = text_width(title, m["title_px"]) + 48
    ph = top - round(18 * scale)
    plate_x = (width - tw) / 2
    lw = 22 + text_width(link, m["px"])
    if plate_x > left + lw + 20:
        shapes.append(_shape("pilot", (left, (top - 24) / 2, lw, 24), "link", link,
                             {"OFFLINE": "needle"}.get(link, "pilot"), LCARS_SIDE_BLOCKS[0][3], mask=[]))
    else:
        plate_x = left
    if plate_x + tw <= width - right:
        shapes.append(_shape("nameplate", (plate_x, (top - ph) / 2, tw, ph), label=title, mask=[],
                             pts=_round_rect(plate_x, (top - ph) / 2, tw, ph, 6)))
        rx = plate_x + tw + 20
    else:
        rx = left
    text = _fit_readout(readout, width - right - rx, text_width, m["px"], "   ")
    if text:
        texts.append({"rect": (rx, 0, width - right - rx, top), "text": text, "colour": "readout", "px": m["px"],
                      "align": "right"})
    by = height - bottom + round(10 * scale)
    bh = bottom - round(20 * scale)
    knob_w = [max(m["knob"] + 12, text_width(b[1], m["px"] - 2) + 10) for b in LCARS_SIDE_BLOCKS if b[0] in SHORTCUT_IDS]
    items = [b for b in LCARS_SIDE_BLOCKS if b[0] in SHORTCUT_IDS]
    widths = dict(zip([b[0] for b in items], knob_w))
    for drop in (None,) + LCARS_DROP_ORDER:
        if drop:
            items = [b for b in items if b[0] != drop]
        if width - left - right - sum(widths[b[0]] + 10 for b in items) >= m["dial_min"]:
            break
    kx = width - right - sum(widths[b[0]] + 10 for b in items) + 10
    dial = (left, by, kx - 14 - left, bh)
    freq = (values or {}).get("freq")
    shapes.append(_shape("dial", dial, label="", mask=[], pts=_round_rect(*dial, 6)))
    shapes[-1]["value"] = freq
    for id_, lab, _c, tip in items:
        w = widths[id_]
        shapes.append(_shape("knob", (kx, by, w, bh), id_, lab, "brass", tip, mask=[]))
        kx += w + 10
    return _done("vintage", scale, shapes, texts, _bands(width, height, margins))


def aviation_frame_layout(width, height, scale=1.0, title="SDS-MANAGER", readout=(), link="OFFLINE",
                          text_width=None, values=None):
    """A glass cockpit: a dark bezel, an annunciator strip across the top (title, boxed link annunciator, readout),
    a signal-strength tape down the left and softkeys along the bottom."""
    m = aviation_metrics(scale)
    text_width = text_width or (lambda text, px: 0.6 * px * len(text))
    e = m["edge"]
    margins = retro_margins("aviation", scale)
    left, top, right, bottom = margins
    shapes = [_shape("bezel", (0, 0, width, height), mask=[])]
    texts = []
    tw = text_width(title, m["title_px"]) + 10
    texts.append({"rect": (left, e, tw, m["top"]), "text": title, "colour": "title", "px": m["title_px"],
                  "align": "left"})
    x = left + tw + 14
    label = f"LINK {link}"
    aw = text_width(label, m["px"]) + 16
    if x + aw <= width - right:
        shapes.append(_shape("annunciator", (x, e + 4, aw, m["top"] - 8), "link", label,
                             {"OFFLINE": "red", "RECEIVING": "green"}.get(link, "cyan"), LCARS_SIDE_BLOCKS[0][3],
                             mask=[]))
        x += aw + 14
    text = _fit_readout(readout, width - right - x, text_width, m["px"], "   ")
    if text:
        texts.append({"rect": (x, e, width - right - x, m["top"]), "text": text, "colour": "readout", "px": m["px"],
                      "align": "right"})
    tape = (e, top, m["tape"], height - top - bottom)
    shapes.append(_shape("tape", tape, mask=[]))
    shapes[-1]["value"] = (values or {}).get("rssi")
    ky = height - e - m["bottom"] + 6
    for (id_, lab, _c, tip), bx, bw in _row_blocks(left, width - right, SHORTCUT_IDS, text_width, m["px"], 14, 8):
        shapes.append(_shape("softkey", (bx, ky, bw, m["bottom"] - 10), id_, lab, "cyan", tip, mask=[]))
    return _done("aviation", scale, shapes, texts, _bands(width, height, margins))


RETRO_LAYOUTS = {"radar": radar_frame_layout, "field": field_frame_layout, "nixie": nixie_frame_layout,
                 "vintage": vintage_frame_layout, "aviation": aviation_frame_layout}
RETRO_METRICS = {"radar": radar_metrics, "field": field_metrics, "nixie": nixie_metrics, "vintage": vintage_metrics,
                 "aviation": aviation_metrics}


def frame_layout(style, width, height, scale=1.0, values=None, **kw):
    if style in RETRO_LAYOUTS:
        return RETRO_LAYOUTS[style](width, height, scale, values=values, **kw)
    return {"crt": crt_frame_layout, "lcd": lcd_frame_layout, "neon": neon_frame_layout,
            "punk": hud_frame_layout}.get(
        style, lcars_frame_layout)(width, height, scale, **kw)


def lcars_font_family(style="lcars"):
    """The first of the style's fonts that is installed (LCARS: Antonio looks most like the real thing), or None."""
    ensure_bundled_fonts()
    try:
        installed = set(QFontDatabase.families())
    except Exception:
        return None
    for name in FRAME_FONTS.get(style, LCARS_FONTS):
        if name in installed:
            return name
    return None


def lcd_digit_family():
    ensure_bundled_fonts()
    try:
        installed = set(QFontDatabase.families())
    except Exception:
        return None
    return next((n for n in LCD_DIGIT_FONTS if n in installed), None)


def lcars_main_css(family, style="lcars", mode="lcars"):
    """Extra rules for the main window in a framed theme: its font on tabs, menus and headings (LCARS also
    on buttons, its font being narrow), and the menu bar in the theme's colours."""
    font = f"font-family:'{family}';" if family else ""
    targets = ("QPushButton, " if style in ("lcars", "lcd") else "") + \
        "QTabBar::tab, QMenuBar, QGroupBox::title, QHeaderView::section, QDockWidget::title"
    if style == "lcd":                       # v1.2.4: segment digits on the status line and Scanner Information too
        targets += ", QLabel#status, QLabel#value, ResponsiveInfo QLabel"
    if style == "crt":
        c = CRT_PALETTES[mode]
        bar, ink, sel_bg, sel_ink, status, radius = c["black"], c["bright"], c["bright"], c["black"], c["mid"], 0
    elif style == "lcd":
        bar, ink, sel_bg, sel_ink, status, radius = LCD["case"], LCD["light"], LCD["light"], LCD["ink"], LCD["ink"], 3
    elif style == "neon":
        bar, ink, sel_bg, sel_ink, status, radius = NEON["bg"], NEON["cyan"], NEON["pink"], NEON["bg"], NEON["cyan"], 8
    elif style == "punk":
        bar, ink, sel_bg, sel_ink, status, radius = PUNK["bg"], PUNK["green"], PUNK["green"], PUNK["dark"], PUNK["cyan"], 2
    elif style == "radar":
        bar, ink, sel_bg, sel_ink, status, radius = RADAR["bg"], RADAR["green"], RADAR["green"], RADAR["dark"], RADAR["cyan"], 4
    elif style == "field":
        f = field_palette(mode)
        bar, ink, sel_bg, sel_ink, status, radius = f["edge"], f["khaki"], f["amber"], f["black"], f["khaki"], 3
    elif style == "nixie":
        bar, ink, sel_bg, sel_ink, status, radius = NIXIE["bg"], NIXIE["orange"], NIXIE["orange"], NIXIE["dark"], NIXIE["orange"], 10
    elif style == "vintage":
        bar, ink, sel_bg, sel_ink, status, radius = (VINTAGE["wood_dark"], VINTAGE["cream"], VINTAGE["brass"],
                                                     VINTAGE["ink"], VINTAGE["ink"], 4)
    elif style == "aviation":
        bar, ink, sel_bg, sel_ink, status, radius = (AVIATION["black"], AVIATION["white"], AVIATION["cyan"],
                                                     AVIATION["black"], AVIATION["cyan"], 2)
    else:
        bar, ink, sel_bg, sel_ink, status, radius = (LCARS["black"], LCARS["orange"], LCARS["orange"], LCARS["black"],
                                                     LCARS["peach"], 9)
    return f"""
        {targets} {{
            {font} }}
        QMenuBar {{ background:{bar}; color:{ink}; font-weight:700; }}
        QMenuBar::item:selected {{ background:{sel_bg}; color:{sel_ink}; border-radius:{radius}px; }}
        QStatusBar {{ color:{status}; }}
    """


class ScanlineOverlay(QWidget):
    """v1.2.3: faint CRT scanlines over the whole main window. Lets every click through."""

    def __init__(self, monitor):
        super().__init__(monitor)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.hide()

    def paintEvent(self, event):
        p = QPainter(self)
        r = event.rect()
        line = QColor(0, 0, 0, 72)
        y = r.top() - r.top() % 3
        while y <= r.bottom():
            p.fillRect(r.left(), y, r.width(), 1, line)
            y += 3
        p.end()


def scanlines_wanted(settings):
    try:
        value = settings.value("theme/scanlines", "true")
    except Exception:
        return True
    if isinstance(value, bool):
        return value
    return not isinstance(value, str) or value.lower() == "true"


class LcarsFrame(QWidget):
    """The frame of the framed themes (v1.2.2 LCARS; v1.2.3 also CRT, LCD and Neon): same layout, drawn in
    each theme's style."""

    def __init__(self, monitor):
        super().__init__(monitor)
        self.monitor = monitor
        self.data = None
        self.hover = self.pressed = None
        self.family = self.digits = None
        self.look = "lcars"
        self.was_active = False
        self.scanlines = None
        self.scanlines_shown = False
        self.setMouseTracking(True)
        self.timer = QTimer(self)
        self.timer.setInterval(1000)
        self.timer.timeout.connect(self.tick)
        self.sweep = 0.0
        self.sweep_timer = QTimer(self)                # v1.2.8: the radar scope's sweep, only in Radar
        self.sweep_timer.setInterval(80)
        self.sweep_timer.timeout.connect(self.sweep_tick)
        self.typer = TerminalTyper()                   # v1.2.11: the CRT link types out with a block cursor
        self.type_timer = QTimer(self)
        self.type_timer.setInterval(TerminalTyper.STEP_MS)
        self.type_timer.timeout.connect(self.type_tick)
        self.hide()

    def lcars_font(self, px, bold=True, family=None):
        family = family or self.family
        f = QFont(family) if family else QFont()
        if not family:
            if self.look == "lcars":
                f.setStretch(75)                   # QFont.Stretch.Condensed
            elif self.look in ("crt", "lcd", "radar"):
                f = mono_font()
            elif self.look == "vintage":
                f = QFont("Serif")
        f.setPixelSize(max(6, int(px)))
        f.setBold(bold)
        return f

    def text_width(self, text, px):
        return QFontMetricsF(self.lcars_font(px)).horizontalAdvance(text)

    def link_state(self):
        m = self.monitor
        if not getattr(m, "connected", False):
            return "OFFLINE"
        status = getattr(m, "status", None)
        try:
            if status is not None and "RECEIVING" in status.text():
                return "RECEIVING"
        except (AttributeError, RuntimeError, TypeError):
            pass
        return "ONLINE"

    def readout(self):
        now = datetime.now()
        lines = [now.strftime("%H:%M:%S"), "UTC " + time.strftime("%H:%M", time.gmtime()), now.strftime("%y.%j")]
        count = getattr(self.monitor, "total_receptions", None)
        if isinstance(count, int):
            lines.append(f"RX {count}")
        return lines

    def relayout(self):
        self.data = frame_layout(self.look, self.width(), self.height(), THEME.scale, readout=self.readout(),
                                 link=self.link_state(), text_width=self.text_width, values=self.frame_values())
        region = QRegion()
        for x, y, w, h in self.data["mask"]:
            region = region.united(QRegion(QRect(x, y, w, h)))
        self.setMask(region)
        self.update()

    def sync(self):
        """Show or hide the frame for the current theme (called after every theme change)."""
        m = self.monitor
        style = frame_style(THEME.mode)
        if style:
            self.look = style
            self.family = lcars_font_family(style)
            self.digits = lcd_digit_family() if style == "lcd" else None
            m.setContentsMargins(*frame_margins(style, THEME.scale))
            m.setStyleSheet(th(m.property("themeCss") or "") + lcars_main_css(self.family, style, THEME.mode))
            self.setGeometry(0, 0, m.width(), m.height())
            self.relayout()
            self.lower()
            self.show()
            self.timer.start()
            if style == "radar":
                self.sweep_timer.start()
            else:
                self.sweep_timer.stop()
            if style == "crt":
                self.typer.set_text("")                # type the link out afresh
                self.typer.set_text(f"[{self.link_state()}]")
                self.type_timer.start()
            else:
                self.type_timer.stop()
            self.was_active = True
        elif self.was_active:
            m.setContentsMargins(0, 0, 0, 0)
            self.hide()
            self.timer.stop()
            self.sweep_timer.stop()
            self.type_timer.stop()
            self.was_active = False
        self.sync_scanlines()
        dock = getattr(m, "live_transcript", None)          # v1.2.12: the Live Transcript in the same style
        if dock is not None:
            dock.restyle()

    def sync_scanlines(self):
        """v1.2.3: scanlines over the main window in the CRT themes (Settings → Appearance can turn them off)."""
        m = self.monitor
        wanted = self.was_active and self.look == "crt" and scanlines_wanted(m.settings)
        self.scanlines_shown = wanted
        if wanted:
            if self.scanlines is None:
                self.scanlines = ScanlineOverlay(m)
            self.scanlines.setGeometry(0, 0, m.width(), m.height())
            self.scanlines.raise_()
            self.scanlines.show()
        elif self.scanlines is not None:
            self.scanlines.hide()

    def type_tick(self):
        """v1.2.11: the CRT link: notice a new state at once, type it out, blink the cursor."""
        if not self.isVisible() or self.look != "crt":
            return
        label = f"[{self.link_state()}]"
        if self.typer.set_text(label):
            self.relayout()                              # the box fits the new state
            return
        if self.typer.step():
            link = next((s for s in (self.data or {}).get("shapes", ()) if s["id"] == "link"), None)
            if link:
                x, y, w, h = link["rect"]
                self.update(QRect(int(x) - 2, int(y) - 2, int(w) + 4, int(h) + 4))

    def tick(self):
        if self.isVisible():
            self.relayout()
        if self.scanlines is not None and self.scanlines.isVisible():
            self.scanlines.raise_()                # above panels docked again since

    def resizeEvent(self, event):
        if THEME.mode in FRAME_MODES:
            self.relayout()
        super().resizeEvent(event)

    def block_at(self, pos):
        for s in (self.data or {}).get("shapes", ()):
            if s["id"] in ("waterfall", "screen", "analyze", "settings", "link"):
                x, y, w, h = s["rect"]
                if x <= pos.x() < x + w and y <= pos.y() < y + h:
                    return s
        return None

    def mouseMoveEvent(self, event):
        s = self.block_at(event.position())
        hover = s["id"] if s else None
        if hover != self.hover:
            self.hover = hover
            self.setCursor(Qt.CursorShape.PointingHandCursor if hover else Qt.CursorShape.ArrowCursor)
            self.setToolTip(s["tip"] if s else "")
            self.update()

    def leaveEvent(self, event):
        self.hover = self.pressed = None
        self.update()

    def mousePressEvent(self, event):
        s = self.block_at(event.position())
        self.pressed = s["id"] if s else None
        if s is None and getattr(self.monitor, "frameless", False):
            self.monitor.start_window_move()          # v1.2.5: the frame moves a window without a title bar
        self.update()

    def mouseReleaseEvent(self, event):
        s = self.block_at(event.position())
        if s and s["id"] == self.pressed:
            self.activate(s["id"])
        self.pressed = None
        self.update()

    def activate(self, id_):
        m = self.monitor
        if id_ == "waterfall":
            m.open_waterfall_window()
        elif id_ == "screen":
            m.screen_mirror.open()
        elif id_ == "analyze":
            m.open_analyze()
        elif id_ == "settings":
            m.open_settings()
        elif id_ == "link":
            m.statusBar().showMessage(f"Link: {self.link_state()}", 4000)

    # ---- drawing ------------------------------------------------------------------------------------------
    @staticmethod
    def polygon(s):
        return QPolygonF([QPointF(x, y) for x, y in s["pts"]])

    @staticmethod
    def alpha(colour, a):
        c = QColor(colour)
        c.setAlpha(a)
        return c

    def glow_outline(self, p, s, colour, width=1.6):
        p.setBrush(Qt.BrushStyle.NoBrush)
        for w, a in ((7, 34), (4, 70)):
            p.setPen(QPen(self.alpha(colour, a), w))
            p.drawPolygon(self.polygon(s))
        p.setPen(QPen(QColor(colour), width))
        p.drawPolygon(self.polygon(s))

    def glow_text(self, p, rect, flags, text, colour, glow):
        p.setPen(self.alpha(glow, 90))
        for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            p.drawText(rect.translated(dx, dy), flags, text)
        p.setPen(QColor(colour))
        p.drawText(rect, flags, text)

    def draw_labels(self, p, s, colour, label=None):
        m = lcars_metrics(THEME.scale, self.look)
        x, y, w, h = s["rect"]
        p.setPen(QColor(colour))
        if s["label"]:
            p.setFont(self.lcars_font(m["label_px"]))
            p.drawText(QRectF(x + 4, y, w - 10, h - 3), Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignBottom,
                       label or s["label"])
        if s["code"]:
            p.setFont(self.lcars_font(m["code_px"], False))
            p.drawText(QRectF(x + 7, y + 3, w - 14, h), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop,
                       s["code"])

    def texts(self):
        for t in self.data["texts"]:
            x, y, w, h = t["rect"]
            align = {"right": Qt.AlignmentFlag.AlignRight, "center": Qt.AlignmentFlag.AlignHCenter,
                     "left": Qt.AlignmentFlag.AlignLeft}[t["align"]]
            yield t, QRectF(x, y, w, h), align | Qt.AlignmentFlag.AlignVCenter

    def paintEvent(self, event):
        if not self.data:
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        getattr(self, "paint_" + self.look, self.paint_lcars)(p)
        p.end()

    def paint_lcars(self, p):
        p.fillRect(self.rect(), QColor(LCARS["black"]))
        p.setPen(Qt.PenStyle.NoPen)
        for s in self.data["shapes"]:
            colour = QColor(LCARS[s["colour"]])
            if s["id"] is not None and s["id"] == self.pressed:
                colour = colour.darker(125)
            elif s["id"] is not None and s["id"] == self.hover:
                colour = colour.lighter(115)
            p.setBrush(QBrush(colour))
            p.drawPolygon(self.polygon(s))
        for s in self.data["shapes"]:
            self.draw_labels(p, s, LCARS["black"])
        for t, rect, flags in self.texts():
            p.setPen(QColor(LCARS[t["colour"]]))
            p.setFont(self.lcars_font(t["px"], t["colour"] == "orange"))
            p.drawText(rect, flags, t["text"])

    def centre_label(self, p, s, colour, text=None, px=None, family=None):
        x, y, w, h = s["rect"]
        p.setPen(QColor(colour))
        p.setFont(self.lcars_font(px or self.metrics()["px"], True, family))
        p.drawText(QRectF(x, y, w, h), Qt.AlignmentFlag.AlignCenter, text if text is not None else s["label"])

    def metrics(self):
        metrics = dict(RETRO_METRICS, crt=crt_metrics, lcd=lcd_metrics, neon=neon_metrics, punk=hud_metrics)
        return metrics.get(self.look, crt_metrics)(THEME.scale)

    def paint_crt(self, p):
        c = CRT_PALETTES.get(THEME.mode, CRT_PALETTES["crt_green"])
        p.fillRect(self.rect(), QColor(c["bg"]))
        for s in self.data["shapes"]:
            if s["kind"] == "bezel":
                self.glow_outline(p, s, c["mid"], 2)
            elif s["kind"] == "line":
                (ax, ay), (bx, by) = s["pts"]
                p.setPen(QPen(QColor(c["dim"]), 1.5))
                p.drawLine(QPointF(ax, ay), QPointF(bx, by))
            elif s["kind"] == "box":
                lit = s["id"] in (self.hover, self.pressed) or (s["id"] == "link" and s["label"] == "RECEIVING")
                if lit:                             # inverse video; RECEIVING stays lit while it lasts
                    p.setPen(Qt.PenStyle.NoPen)
                    p.setBrush(QBrush(QColor(c["mid"] if s["id"] == self.pressed else c["bright"])))
                    p.drawPolygon(self.polygon(s))
                # v1.2.10 monochrome: OFFLINE is the dimmer phosphor rather than red.
                ink = c["black"] if lit else (c["mid"] if s["label"] == "OFFLINE" else c["bright"])
                if s["id"] == "link":
                    self.terminal_label(p, s, ink)
                else:
                    self.centre_label(p, s, ink, f"[{s['label']}]")
        for t, rect, flags in self.texts():
            p.setFont(self.lcars_font(t["px"], t["colour"] == "title"))
            self.glow_text(p, rect, flags, t["text"], c["bright"], c["mid"])

    def terminal_label(self, p, s, ink):
        """v1.2.11: the link as terminal output: typed so far, then a block cursor (solid while typing, blinking
        after), left-aligned so the line grows to the right."""
        x, y, w, h = s["rect"]
        text = f"[{s['label']}]"
        same = self.typer.text == text                 # a new state not picked up yet starts empty
        visible = self.typer.visible() if same else ""
        cursor = self.typer.cursor_on() if same else True
        font = self.lcars_font(self.metrics()["px"])
        p.setFont(font)
        p.setPen(QColor(ink))
        fm = QFontMetricsF(font)
        tx = x + 7
        p.drawText(QRectF(tx, y, w - 7, h), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, visible)
        if cursor:
            cx = tx + fm.horizontalAdvance(visible)
            ch = fm.ascent() + fm.descent()
            p.fillRect(QRectF(cx + 1, y + (h - ch) / 2, fm.horizontalAdvance("M"), ch), QColor(ink))

    def paint_lcd(self, p):
        p.fillRect(self.rect(), QColor(LCD["case"]))
        for s in self.data["shapes"]:
            if s["kind"] == "display":
                p.setPen(QPen(QColor(LCD["key"]), 3))
                p.setBrush(QBrush(QColor(LCD["panel"])))
                p.drawPolygon(self.polygon(s))
            elif s["kind"] == "led":
                x, y, w, h = s["rect"]
                if s["id"] in (self.hover, self.pressed):
                    p.setPen(Qt.PenStyle.NoPen)
                    p.setBrush(QBrush(self.alpha(LCD["ink"], 40)))
                    p.drawRect(QRectF(x, y, w, h))
                led = {"OFFLINE": "#c0392b", "RECEIVING": "#f1c40f"}.get(s["label"], "#2ecc71")
                r = min(7.0, h / 3)
                p.setPen(QPen(QColor(LCD["ink"]), 1.5))
                p.setBrush(QBrush(QColor(led)))
                p.drawEllipse(QPointF(x + 4 + r, y + h / 2), r, r)
                p.setPen(QColor(LCD["ink"]))
                p.setFont(self.lcars_font(self.metrics()["px"], True, self.digits))
                p.drawText(QRectF(x + 2 * r + 12, y, w - 2 * r - 12, h),
                           Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, s["label"])
            elif s["kind"] == "key":
                colour = QColor(LCD["key_hi"])
                if s["id"] == self.pressed:
                    colour = QColor(LCD["ink"])
                elif s["id"] == self.hover:
                    colour = colour.lighter(125)
                p.setPen(QPen(QColor(LCD["case"]).darker(140), 1.5))
                p.setBrush(QBrush(colour))
                p.drawPolygon(self.polygon(s))
                self.centre_label(p, s, LCD["light"])
        for t, rect, flags in self.texts():
            p.setFont(self.lcars_font(t["px"], t["colour"] == "ink", self.digits if t["colour"] == "digits" else None))
            p.setPen(QColor(LCD["ink"]))
            p.drawText(rect, flags, t["text"])

    def paint_neon(self, p):
        m = self.metrics()
        p.fillRect(self.rect(), QColor(NEON["bg"]))
        sunset = QLinearGradient(0, 0, self.width(), 0)
        for at, colour in ((0.0, NEON["orange"]), (0.45, NEON["pink"]), (1.0, NEON["purple"])):
            sunset.setColorAt(at, QColor(colour))
        for s in self.data["shapes"]:
            x, y, w, h = s["rect"]
            if s["kind"] == "sunset":
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(QBrush(sunset))
                p.drawPolygon(self.polygon(s))
                p.setPen(QPen(self.alpha(NEON["bg"], 90), 2))      # the sun's stripes
                for i in range(1, 4):
                    yy = y + h * (0.55 + 0.13 * i)
                    p.drawLine(QPointF(x + m["radius"], yy), QPointF(x + w - m["radius"], yy))
            elif s["kind"] == "grid":
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(QBrush(QColor(NEON["panel"])))
                p.drawPolygon(self.polygon(s))
                p.save()
                path = QPainterPath()
                path.addPolygon(self.polygon(s))
                p.setClipPath(path)
                p.setPen(QPen(self.alpha(NEON["pink"], 140), 1))
                cx = self.width() / 2
                for i in range(1, 6):
                    ly = y + h * (i / 5) ** 1.8
                    p.drawLine(QPointF(x, ly), QPointF(x + w, ly))
                for i in range(-30, 31):
                    p.drawLine(QPointF(cx + i * 8, y), QPointF(cx + i * 70, y + h * 1.2))
                p.restore()
                self.glow_outline(p, s, NEON["cyan"], 1.2)
            elif s["kind"] == "glowbox":
                self.glow_outline(p, s, NEON["pink"], 1.4)
            elif s["kind"] == "pill":
                colour = NEON[s["colour"]]
                fill = QColor(NEON["panel"])
                if s["id"] == self.pressed:
                    fill = self.alpha(colour, 130)
                elif s["id"] == self.hover:
                    fill = self.alpha(colour, 70)
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(QBrush(fill))
                p.drawPolygon(self.polygon(s))
                self.glow_outline(p, s, colour, 1.6)
                self.centre_label(p, s, NEON["white"] if s["id"] in (self.hover, self.pressed) else colour)
        for t, rect, flags in self.texts():
            p.setFont(self.lcars_font(t["px"], t["colour"] == "title"))
            self.glow_text(p, rect, flags, t["text"], NEON["white"], NEON["purple"] if t["colour"] == "readout"
                           else NEON["pink"])

    def paint_punk(self, p):
        m = self.metrics()
        p.fillRect(self.rect(), QColor(PUNK["bg"]))
        for s in self.data["shapes"]:
            x, y, w, h = s["rect"]
            if s["kind"] == "circles":              # the title, one letter in each ring
                d = m["circle"]
                cx = x
                p.setFont(self.lcars_font(round(d * 0.55)))
                for ch in s["label"]:
                    if ch == " ":
                        cx += d // 2
                        continue
                    for wdt, a in ((5, 45), (2, 255)):
                        p.setPen(QPen(self.alpha(PUNK["green"], a), wdt))
                        p.setBrush(Qt.BrushStyle.NoBrush)
                        p.drawEllipse(QRectF(cx, y, d, d))
                    p.setPen(QColor(PUNK["green"]))
                    p.drawText(QRectF(cx, y, d, d), Qt.AlignmentFlag.AlignCenter, ch)
                    cx += d + 6
            elif s["kind"] == "tile":               # filled square keys with dark labels
                colour = QColor(PUNK[s["colour"]])
                if s["id"] == self.pressed:
                    colour = colour.darker(135)
                elif s["id"] == self.hover:
                    colour = colour.lighter(120)
                p.setPen(QPen(self.alpha(PUNK[s["colour"]], 90), 4))
                p.setBrush(QBrush(colour))
                p.drawRect(QRectF(x, y, w, h))
                p.setPen(QColor(PUNK["dark"]))
                p.setFont(self.lcars_font(m["code_px"], False))
                p.drawText(QRectF(x + 5, y + 3, w - 10, h), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop,
                           s["code"])
                p.setFont(self.lcars_font(m["px"]))
                p.drawText(QRectF(x + 2, y + 8, w - 4, h - 8), Qt.AlignmentFlag.AlignCenter, s["label"])
            elif s["kind"] == "chamfer":
                self.glow_outline(p, s, PUNK["cyan"], 1.6)
            elif s["kind"] == "ruler":              # a tick ruler with numbered marks, V00, V01…
                base = y + 4
                p.setPen(QPen(QColor(PUNK["green"]), 1.2))
                p.drawLine(QPointF(x, base), QPointF(x + w, base))
                step = max(8.0, m["circle"] / 3)
                p.setFont(self.lcars_font(m["code_px"], False))
                i, tx = 0, x
                while tx <= x + w:
                    major = i % 5 == 0
                    p.drawLine(QPointF(tx, base), QPointF(tx, base + (8 if major else 4)))
                    if major and tx + 30 <= x + w:
                        p.drawText(QRectF(tx + 2, base + 6, 40, h - 8),
                                   Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, f"V{i // 5:02d}")
                    i += 1
                    tx += step
        for t, rect, flags in self.texts():
            p.setFont(self.lcars_font(t["px"], t["colour"] == "title"))
            self.glow_text(p, rect, flags, t["text"], PUNK["green"] if t["colour"] == "title" else PUNK["cyan"],
                           PUNK["green"])

    # ---- v1.2.8 painters ----------------------------------------------------------------------------------------
    def frame_values(self):
        """The frequency (MHz) and signal (dBm) on show, for the vintage dial and the cockpit tape."""
        fields = getattr(self.monitor, "fields", None) or {}

        def number(name):
            try:
                text = fields[name].text()
            except (KeyError, AttributeError, RuntimeError, TypeError):
                return None
            match = re.search(r"-?\d+(?:\.\d+)?", text if isinstance(text, str) else "")
            return float(match.group()) if match else None
        rssi = number("RSSI")
        return {"freq": number("Frequency"), "rssi": rssi if rssi is not None and rssi > -200 else None}

    def sweep_tick(self):
        """Radar: move the sweep and repaint only the scope."""
        self.sweep = (getattr(self, "sweep", 0.0) + 6.0) % 360
        for s in (self.data or {}).get("shapes", ()):
            if s.get("kind") == "scope":
                x, y, w, h = s["rect"]
                self.update(QRect(int(x) - 2, int(y) - 2, int(w) + 4, int(h) + 4))

    def paint_radar(self, p):
        r = RADAR
        p.fillRect(self.rect(), QColor(r["bg"]))
        for s in self.data["shapes"]:
            x, y, w, h = s["rect"]
            k = s["kind"]
            if k == "scope":
                d = min(w, h) - 4
                cx, cy, rad = x + w / 2, y + h / 2, d / 2
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(QBrush(QColor(r["panel"])))
                p.drawEllipse(QPointF(cx, cy), rad, rad)
                sweep = getattr(self, "sweep", 0.0)
                for i in range(24):                     # the fading trail behind the sweep line
                    p.setBrush(QBrush(self.alpha(r["green"], max(0, 70 - i * 3))))
                    p.drawPie(QRectF(cx - rad, cy - rad, d, d), int((sweep + i * 3) * 16), 3 * 16)
                p.setBrush(Qt.BrushStyle.NoBrush)
                p.setPen(QPen(QColor(r["grid"]), 1.2))
                for f in (0.33, 0.66, 1.0):
                    p.drawEllipse(QPointF(cx, cy), rad * f, rad * f)
                p.drawLine(QPointF(cx - rad, cy), QPointF(cx + rad, cy))
                p.drawLine(QPointF(cx, cy - rad), QPointF(cx, cy + rad))
                p.setPen(QPen(QColor(r["green"]), 2))
                a = math.radians(sweep)
                p.drawLine(QPointF(cx, cy), QPointF(cx + rad * math.cos(a), cy - rad * math.sin(a)))
                p.setPen(QPen(QColor(r["dim"]), 1.5))
                p.drawEllipse(QPointF(cx, cy), rad, rad)
            elif k == "button":
                colour = r[s["colour"]]
                fill = QColor(r["panel"])
                if s["id"] == self.pressed:
                    fill = self.alpha(colour, 140)
                elif s["id"] == self.hover:
                    fill = self.alpha(colour, 60)
                p.setPen(QPen(QColor(colour), 1.4))
                p.setBrush(QBrush(fill))
                p.drawPolygon(self.polygon(s))
                self.centre_label(p, s, colour)
            elif k == "outline":
                p.setPen(QPen(QColor(r["dim"]), 1))
                p.setBrush(Qt.BrushStyle.NoBrush)
                p.drawRect(QRectF(x, y, w, h))
                p.setPen(QPen(QColor(r["green"]), 2))
                c = 14
                for (ax, ay, dx, dy) in ((x, y, 1, 1), (x + w, y, -1, 1), (x, y + h, 1, -1), (x + w, y + h, -1, -1)):
                    p.drawLine(QPointF(ax, ay), QPointF(ax + dx * c, ay))
                    p.drawLine(QPointF(ax, ay), QPointF(ax, ay + dy * c))
        for t, rect, flags in self.texts():
            p.setFont(self.lcars_font(t["px"], t["colour"] == "title"))
            p.setPen(QColor(r["green"] if t["colour"] == "title" else r["cyan"]))
            p.drawText(rect, flags, t["text"])

    def paint_field(self, p):
        f = field_palette(THEME.mode)
        w_, h_ = self.width(), self.height()
        p.fillRect(self.rect(), QColor(f["plate"]))
        p.setPen(QPen(self.alpha(f["edge"], 60), 1))      # brushed-metal lines
        y = 2
        while y < h_:
            p.drawLine(QPointF(0, y), QPointF(w_, y))
            y += 4
        left, top, right, bottom = retro_margins("field", THEME.scale)
        p.setPen(QPen(QColor(f["edge"]), 3))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawRect(QRectF(left - 2, top - 2, w_ - left - right + 4, h_ - top - bottom + 4))
        m = self.metrics()
        for s in self.data["shapes"]:
            x, y, w, h = s["rect"]
            k = s["kind"]
            if k == "screw":
                p.setPen(QPen(QColor(f["edge"]), 1))
                p.setBrush(QBrush(QColor(f["screw"])))
                p.drawEllipse(QRectF(x, y, w, h))
                p.drawLine(QPointF(x + 2, y + h / 2), QPointF(x + w - 2, y + h / 2))
            elif k == "window":
                p.setPen(QPen(QColor(f["edge"]), 2))
                p.setBrush(QBrush(QColor(f["window"])))
                p.drawRect(QRectF(x, y, w, h))
            elif k == "lamp":
                lamp = f.get(s["colour"], f["amber"])
                d = m["lamp"]
                cy = y + h / 2
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(QBrush(self.alpha(lamp, 70)))
                p.drawEllipse(QPointF(x + d / 2 + 2, cy), d / 2 + 4, d / 2 + 4)
                p.setPen(QPen(QColor(f["edge"]), 1.5))
                p.setBrush(QBrush(QColor(lamp)))
                p.drawEllipse(QPointF(x + d / 2 + 2, cy), d / 2, d / 2)
                p.setPen(QColor(f["khaki"]))
                p.setFont(self.lcars_font(m["px"]))
                p.drawText(QRectF(x + d + 10, y, w - d - 10, h), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
                           s["label"])
            elif k == "toggle":                       # a toggle switch with its label beside it
                tw = m["toggle"]
                bx, by = x + 4, y + (h - tw) / 2
                on = s["id"] in (self.hover, self.pressed)
                p.setPen(QPen(QColor(f["edge"]), 1.5))
                p.setBrush(QBrush(QColor(f["plate_dark"])))
                p.drawRoundedRect(QRectF(bx, by, tw * 0.62, tw), 3, 3)
                lever_y = by + (tw * 0.25 if on else tw * 0.75)
                p.setPen(QPen(QColor(f["screw"]), 4))
                p.drawLine(QPointF(bx + tw * 0.31, by + tw / 2), QPointF(bx + tw * 0.31, lever_y))
                p.setPen(QColor(f["amber"] if s["id"] == self.pressed else f["khaki"]))
                p.setFont(self.lcars_font(m["px"]))
                p.drawText(QRectF(bx + tw * 0.62 + 8, y, w - tw, h),
                           Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, s["label"])
        for t, rect, flags in self.texts():
            p.setFont(self.lcars_font(t["px"], True))
            if t["colour"] == "amber":
                self.glow_text(p, rect, flags, t["text"], f["amber"], f["amber"])
            else:
                p.setPen(QColor(f["khaki"]))
                p.drawText(rect, flags, t["text"])

    def paint_nixie(self, p):
        n = NIXIE
        p.fillRect(self.rect(), QColor(n["bg"]))
        m = self.metrics()
        for s in self.data["shapes"]:
            x, y, w, h = s["rect"]
            k = s["kind"]
            if k == "base":
                p.setPen(QPen(QColor(n["glass"]), 1.5))
                p.setBrush(QBrush(QColor(n["base"])))
                p.drawPolygon(self.polygon(s))
            elif k == "tube":                         # glass tube, faint mesh, glowing numeral
                p.setPen(QPen(self.alpha(n["cream"], 70), 1.2))
                p.setBrush(QBrush(self.alpha(n["glass"], 120)))
                p.drawPolygon(self.polygon(s))
                p.setPen(QPen(self.alpha(n["dim"], 120), 0.6))
                for i in range(1, 6):
                    p.drawLine(QPointF(x + 4, y + h * i / 6), QPointF(x + w - 4, y + h * i / 6))
                if s["label"].strip():
                    p.setFont(self.lcars_font(h * 0.62, False))
                    self.glow_text(p, QRectF(x, y, w, h), Qt.AlignmentFlag.AlignCenter, s["label"], n["orange"],
                                   n["glow"])
            elif k == "bulb":
                d = m["bulb"]
                cy = y + h / 2
                lit = n["red"] if s["colour"] == "red" else n["orange"]
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(QBrush(self.alpha(lit, 80)))
                p.drawEllipse(QPointF(x + d / 2 + 2, cy), d / 2 + 4, d / 2 + 4)
                p.setBrush(QBrush(QColor(lit)))
                p.drawEllipse(QPointF(x + d / 2 + 2, cy), d / 2 - 2, d / 2 - 2)
                p.setFont(self.lcars_font(m["px"]))
                p.setPen(QColor(n["orange"]))
                p.drawText(QRectF(x + d + 10, y, w - d - 10, h), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
                           s["label"])
            elif k == "capsule":
                fill = self.alpha(n["glass"], 110)
                if s["id"] == self.pressed:
                    fill = self.alpha(n["orange"], 120)
                elif s["id"] == self.hover:
                    fill = self.alpha(n["orange"], 50)
                p.setPen(QPen(self.alpha(n["cream"], 90), 1.2))
                p.setBrush(QBrush(fill))
                p.drawPolygon(self.polygon(s))
                p.setFont(self.lcars_font(m["px"]))
                self.glow_text(p, QRectF(x, y, w, h), Qt.AlignmentFlag.AlignCenter, s["label"], n["orange"], n["glow"])
        for t, rect, flags in self.texts():
            p.setFont(self.lcars_font(t["px"], t["colour"] == "title"))
            self.glow_text(p, rect, flags, t["text"], n["orange"], n["glow"])

    def paint_vintage(self, p):
        v = VINTAGE
        w_, h_ = self.width(), self.height()
        grain = QLinearGradient(0, 0, 0, h_)
        grain.setColorAt(0.0, QColor(v["wood_light"]))
        grain.setColorAt(0.5, QColor(v["wood"]))
        grain.setColorAt(1.0, QColor(v["wood_dark"]))
        p.fillRect(self.rect(), QBrush(grain))
        p.setPen(QPen(self.alpha(v["wood_dark"], 70), 1))     # wood grain
        for i in range(0, h_, 7):
            p.drawLine(QPointF(0, i), QPointF(w_, i + 3 * math.sin(i / 23.0)))
        m = self.metrics()
        for s in self.data["shapes"]:
            x, y, w, h = s["rect"]
            k = s["kind"]
            if k == "nameplate":
                brass = QLinearGradient(0, y, 0, y + h)
                brass.setColorAt(0.0, QColor(v["brass"]).lighter(125))
                brass.setColorAt(1.0, QColor(v["brass_dark"]))
                p.setPen(QPen(QColor(v["brass_dark"]), 1.5))
                p.setBrush(QBrush(brass))
                p.drawPolygon(self.polygon(s))
                p.setFont(self.lcars_font(m["title_px"], True))
                p.setPen(self.alpha(v["cream"], 160))
                p.drawText(QRectF(x, y + 1, w, h), Qt.AlignmentFlag.AlignCenter, s["label"])
                p.setPen(QColor(v["ink"]))
                p.drawText(QRectF(x, y, w, h), Qt.AlignmentFlag.AlignCenter, s["label"])
            elif k == "pilot":
                lamp = v["needle"] if s["colour"] == "needle" else v["pilot"]
                cy = y + h / 2
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(QBrush(self.alpha(lamp, 90)))
                p.drawEllipse(QPointF(x + 9, cy), 11, 11)
                p.setPen(QPen(QColor(v["brass_dark"]), 2))
                p.setBrush(QBrush(QColor(lamp)))
                p.drawEllipse(QPointF(x + 9, cy), 7, 7)
                p.setPen(QColor(v["cream"]))
                p.setFont(self.lcars_font(m["px"]))
                p.drawText(QRectF(x + 22, y, w - 22, h), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
                           s["label"])
            elif k == "dial":                         # the slide-rule dial, log scale 25–1300 MHz
                p.setPen(QPen(QColor(v["brass_dark"]), 3))
                p.setBrush(QBrush(QColor(v["dial"])))
                p.drawPolygon(self.polygon(s))
                x0, x1 = x + 14, x + w - 14
                p.setFont(self.lcars_font(max(7, m["px"] - 2), False))
                for mhz in (25, 30, 40, 50, 75, 100, 150, 200, 300, 400, 500, 700, 900, 1300):
                    tx = dial_position(mhz, x0, x1)
                    major = mhz in (25, 50, 100, 200, 400, 900, 1300)
                    p.setPen(QPen(QColor(v["ink"]), 1.2))
                    p.drawLine(QPointF(tx, y + 8), QPointF(tx, y + (20 if major else 14)))
                    if major and x1 - x0 > 260:
                        p.drawText(QRectF(tx - 30, y + 20, 60, 16), Qt.AlignmentFlag.AlignCenter, str(mhz))
                p.drawText(QRectF(x0, y + h - 20, x1 - x0, 16), Qt.AlignmentFlag.AlignCenter, "MEGACYCLES")
                nx = dial_position(s.get("value"), x0, x1)
                if nx is not None:
                    p.setPen(QPen(QColor(v["needle"]), 2.5))
                    p.drawLine(QPointF(nx, y + 5), QPointF(nx, y + h - 5))
            elif k == "knob":
                d = m["knob"]
                cx, cy = x + w / 2, y + d / 2 + 2
                knob = QLinearGradient(cx - d / 2, cy - d / 2, cx + d / 2, cy + d / 2)
                knob.setColorAt(0.0, QColor(v["brass"]).lighter(130))
                knob.setColorAt(1.0, QColor(v["brass_dark"]))
                p.setPen(QPen(QColor(v["wood_dark"]), 2))
                p.setBrush(QBrush(knob))
                p.drawEllipse(QPointF(cx, cy), d / 2, d / 2)
                turned = 55 if s["id"] in (self.hover, self.pressed) else 0
                a = math.radians(90 - turned)
                p.setPen(QPen(QColor(v["ink"]), 2.5))
                p.drawLine(QPointF(cx, cy), QPointF(cx + d * 0.4 * math.cos(a), cy - d * 0.4 * math.sin(a)))
                p.setPen(QColor(v["cream"]))
                p.setFont(self.lcars_font(max(7, m["px"] - 2), True))
                p.drawText(QRectF(x - 4, cy + d / 2 + 2, w + 8, h - d - 4), Qt.AlignmentFlag.AlignHCenter
                           | Qt.AlignmentFlag.AlignTop, s["label"])
        for t, rect, flags in self.texts():
            p.setFont(self.lcars_font(t["px"], False))
            p.setPen(QColor(v["cream"]))
            p.drawText(rect, flags, t["text"])

    def paint_aviation(self, p):
        a = AVIATION
        p.fillRect(self.rect(), QColor(a["bezel"]))
        left, top, right, bottom = retro_margins("aviation", THEME.scale)
        p.setPen(QPen(QColor(a["bezel_hi"]), 2))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawRoundedRect(QRectF(left - 3, top - 3, self.width() - left - right + 6,
                                 self.height() - top - bottom + 6), 6, 6)
        m = self.metrics()
        for s in self.data["shapes"]:
            x, y, w, h = s["rect"]
            k = s["kind"]
            if k == "annunciator":
                colour = a[s["colour"]]
                p.setPen(QPen(QColor(colour), 1.5))
                p.setBrush(QBrush(QColor(a["black"])))
                p.drawRect(QRectF(x, y, w, h))
                self.centre_label(p, s, colour)
            elif k == "tape":                         # signal strength tape, −120 to −20 dBm, value boxed
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(QBrush(QColor(a["black"])))
                p.drawRect(QRectF(x, y, w, h))
                value = s.get("value")
                centre = value if isinstance(value, (int, float)) else -80.0
                ppd = 4.0                              # pixels per dB
                p.setFont(self.lcars_font(max(7, m["px"] - 2), False))
                for db in range(-140, 1, 5):
                    ty = y + h / 2 - (db - centre) * ppd
                    if not y + 2 <= ty <= y + h - 2:
                        continue
                    major = db % 10 == 0
                    p.setPen(QPen(QColor(a["white"]), 1))
                    p.drawLine(QPointF(x + w - (12 if major else 6), ty), QPointF(x + w, ty))
                    if major:
                        p.drawText(QRectF(x + 2, ty - 8, w - 16, 16),
                                   Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter, str(db))
                box = QRectF(x, y + h / 2 - 13, w, 26)
                p.setPen(QPen(QColor(a["green"] if value is not None else a["amber"]), 1.5))
                p.setBrush(QBrush(QColor(a["black"])))
                p.drawRect(box)
                p.setFont(self.lcars_font(m["px"], True))
                p.setPen(QColor(a["white"] if value is not None else a["amber"]))
                p.drawText(box, Qt.AlignmentFlag.AlignCenter, f"{value:.0f}" if value is not None else "---")
                p.setFont(self.lcars_font(max(7, m["px"] - 3), False))
                p.setPen(QColor(a["cyan"]))
                p.drawText(QRectF(x, y + 2, w, 14), Qt.AlignmentFlag.AlignCenter, "RSSI dBm")
            elif k == "softkey":
                fill = QColor(a["bezel_hi"])
                if s["id"] == self.pressed:
                    fill = QColor(a["cyan"])
                elif s["id"] == self.hover:
                    fill = fill.lighter(130)
                p.setPen(QPen(QColor(a["black"]), 1.5))
                p.setBrush(QBrush(fill))
                p.drawRoundedRect(QRectF(x, y, w, h), 4, 4)
                self.centre_label(p, s, a["black"] if s["id"] == self.pressed else a["cyan"])
        for t, rect, flags in self.texts():
            p.setFont(self.lcars_font(t["px"], t["colour"] == "title"))
            p.setPen(QColor(a["white"] if t["colour"] == "title" else a["green"]))
            p.drawText(rect, flags, t["text"])


# ---- SDS-Manager's side --------------------------------------------------------------------------------------
class ManagerFrame(LcarsFrame):
    """The frame on SDS-Manager's main window. The link is the scanner's card (ONLINE when it is connected), the
    shortcuts open the Favorites List editor, Keys & Tags, Export to Scanner and Settings."""

    def link_state(self):
        try:
            return "ONLINE" if getattr(self.monitor, "detected_scanners", None) else "OFFLINE"
        except (AttributeError, RuntimeError):
            return "OFFLINE"

    def readout(self):
        now = datetime.now()
        return [now.strftime("%H:%M:%S"), "UTC " + time.strftime("%H:%M", time.gmtime()), now.strftime("%y.%j")]

    def frame_values(self):
        return {"freq": None, "rssi": None}

    def sync_scanlines(self):
        m = self.monitor
        wanted = self.was_active and self.look == "crt" and m.frame_scanlines()
        self.scanlines_shown = wanted
        if wanted:
            if self.scanlines is None:
                self.scanlines = ScanlineOverlay(m)
            self.scanlines.setGeometry(0, 0, m.width(), m.height())
            self.scanlines.raise_()
            self.scanlines.show()
        elif self.scanlines is not None:
            self.scanlines.hide()

    def activate(self, id_):
        m = self.monitor
        action = {"waterfall": "edit_favorites_list", "screen": "open_keys_and_tags", "analyze": "export_to_scanner",
                  "settings": "edit_preferences"}.get(id_)
        if action:
            getattr(m, action)()
        elif id_ == "link":
            m.statusBar().showMessage("Scanner: " + ("connected" if self.link_state() == "ONLINE"
                                                     else "not connected"), 4000)
