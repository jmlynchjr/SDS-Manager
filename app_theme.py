# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (c) 2026 J. Lynch. See LICENSE.
"""Themes shared with SDS100 Monitor: Dark, Light, System (follow KDE), Night (red) and, from v0.1.43, every
framed theme (LCARS / Starship console, CRT, LCD, Neon, Punk, Radar, Field radio, Nixie, Vintage receiver,
Glass cockpit), six accents and four text sizes. Pure Python (no Qt) so it can be tested; ui_extras applies the
result to the application and app_frames draws the frames.

Every colour is written as one of the original dark-theme values. Those values are keys: each has a role
(background, text, status colour, button fill, accent), and the theme works out what that role looks like
in the chosen mode and accent. The engine is the same one SDS100 Monitor v1.1.40+ uses, so both programs
look alike with the same settings.
"""
from pathlib import Path
import re

import colorsys

# v0.1.43: from SDS100 Monitor 1.2.12 (sds100_monitor.py), unchanged, so both programs theme alike.
THEME_MODES = {"dark": "Dark", "light": "Light", "system": "System (follow KDE)",
               "night": "Night (red)", "lcars": "Starship console"}
THEME_MODES.update({"crt_green": "CRT (green)", "crt_amber": "CRT (amber)", "lcd": "LCD",
                    "neon": "Neon", "punk": "Punk"})           # v1.2.3; Punk v1.2.4
THEME_MODES.update({"radar": "Radar", "field": "Field radio (olive)", "field_coyote": "Field radio (coyote)",
                    "nixie": "Nixie", "vintage": "Vintage receiver",
                    "aviation": "Glass cockpit"})             # v1.2.8; coyote v1.2.10
FRAME_MODES = ("lcars", "crt_green", "crt_amber", "lcd", "neon", "punk", "radar", "field", "field_coyote", "nixie",
               "vintage", "aviation")    # modes with a frame round the main window
NO_ACCENT_MODES = ("night",) + FRAME_MODES                          # modes with their own fixed colours


def frame_style(mode):
    """The frame drawing style of a mode: lcars, crt, lcd or neon (None for no frame)."""
    if mode not in FRAME_MODES:
        return None
    if mode.startswith("crt"):
        return "crt"
    return "field" if mode.startswith("field") else mode


# LCARS block colours (v1.2.2), our own picks in the style: used as they are, never transformed.
LCARS = {"orange": "#ff9f3a", "peach": "#ffc898", "tan": "#d8a878", "lilac": "#c79bd9",
         "periwinkle": "#9ea7ff", "periwinkle_hi": "#bcc2ff", "blue": "#88b8f0", "red": "#e2716b",
         "gold": "#f2c45a", "dim": "#4a3a2c", "black": "#000000"}
# v1.2.3: the other framed themes' own colours, also used as they are.
CRT_PALETTES = {"crt_green": {"hue": 135, "bright": "#5cff8f", "mid": "#2fc862", "dim": "#16602e",
                              "bg": "#010803", "black": "#000000"},
                "crt_amber": {"hue": 38, "bright": "#ffbb45", "mid": "#d98d1a", "dim": "#6a430b",
                              "bg": "#080501", "black": "#000000"}}
LCD = {"hue": 80, "light": "#d3dcbf", "ink": "#1b2414", "case": "#2b3025", "key": "#3d4636",
       "key_hi": "#4d5844", "red": "#5e2b24", "gold": "#55581f", "panel": "#b9c4a2"}
NEON = {"pink": "#ff2bd6", "cyan": "#21eaff", "purple": "#a55bff", "yellow": "#ffe94d", "orange": "#ff8a3d",
        "red": "#ff4d6a", "bg": "#0d0618", "panel": "#170b2c", "white": "#fdfbff"}
# v1.2.8
RADAR = {"bg": "#020a06", "panel": "#06140c", "green": "#39ff9c", "cyan": "#2ee6ff", "dim": "#1d6b47",
         "grid": "#0f3d29", "dark": "#00160b", "mint": "#d9ffe9", "amber": "#ffc04d", "red": "#ff5a5a"}
FIELD = {"plate": "#565e38", "plate_dark": "#3a4024", "edge": "#1f2315", "khaki": "#d8cfa0", "khaki_hi": "#efe6c0",
         "amber": "#ffb21e", "screw": "#8b8f7a", "window": "#120d04", "black": "#0b0c08", "lamp_red": "#e03b2e",
         "lamp_green": "#3fd16a"}
# v1.2.10: the same field radio in coyote brown (case, panels and text; the amber readout and lamps stay).
FIELD_COYOTE = {"plate": "#6b5134", "plate_dark": "#4d3a25", "edge": "#221a10", "khaki": "#eadbb8",
                "khaki_hi": "#f6ecd2", "amber": "#ffb326", "screw": "#a0968a", "window": "#140e06",
                "black": "#0d0a06", "lamp_red": "#e2402f", "lamp_green": "#43cf6b"}
FIELD_PALETTES = {"field": FIELD, "field_coyote": FIELD_COYOTE}


def field_palette(mode):
    return FIELD_PALETTES.get(mode, FIELD)


NIXIE = {"bg": "#0b0604", "base": "#1d140d", "glass": "#3b2a20", "orange": "#ff8a2a", "glow": "#ff5a00",
         "dim": "#5a2a10", "cream": "#ffd9b0", "red": "#ff4040", "dark": "#140600"}
VINTAGE = {"wood": "#5a3418", "wood_dark": "#3b200d", "wood_light": "#7a4a22", "brass": "#c9a14a",
           "brass_dark": "#7c5d1f", "cream": "#f3e6c6", "dial": "#efe1b5", "ink": "#2b1a0c", "needle": "#c0261c",
           "pilot": "#ffb347", "panel": "#e9dcc0"}
AVIATION = {"black": "#050607", "bezel": "#26292e", "bezel_hi": "#3a3f47", "white": "#f2f5f7", "cyan": "#29e4ff",
            "magenta": "#ff4fe0", "green": "#43e05a", "amber": "#ffbf2e", "red": "#ff4343"}
PUNK = {"green": "#2bff88", "cyan": "#22d8ff", "blue": "#3d7bff", "lime": "#b6ff3b", "teal": "#00e0b8",
        "red": "#ff4d6a", "bg": "#020c0c", "panel": "#061a1a", "white": "#effffa", "dark": "#012010"}
THEME_ACCENTS = {"blue": ("Blue", 210), "red": ("Red", 0), "green": ("Green", 140),
                 "amber": ("Amber", 38), "purple": ("Purple", 275), "teal": ("Teal", 178)}
TEXT_SIZES = {"small": ("Small", 0.86), "normal": ("Normal", 1.0),
              "large": ("Large", 1.15), "xlarge": ("Extra large", 1.3)}
# The Scanner Screen mirror shows the scanner's own display colours.
FIXED_COLOURS = {"#000000", "#05080d", "#111111", "#0d1d3a", "#f0f0f0", "#f4f4f0",
                 "#f2f6ff", "#8fa3ba"}
# Coloured button backgrounds with white text: kept as they are in Light.
FILL_COLOURS = {"#344d71", "#536779", "#566476", "#7654a6", "#8a3b3b", "#263849",
                "#435c77", "#1b8a5a", "#a87d15", "#bd6b23", "#9c3b2e", "#a83232",
                "#5b4a1e", "#7d6420", "#a5841f", "#2f9e62", "#39424e", "#1c2028"}
LCARS_KEYS = set()                    # filled in after LCARS (below the Theme helpers)
ACCENT_FILLS = {"#2167b1", "#344d71", "#245b91", "#2975b8", "#426789"}
ACCENT_LINES = {"#69b8ef", "#76d5f4", "#83c3e9", "#85dcff", "#69a8d6", "#6d9fc6",
                "#567c9f", "#dceeff", "#3d8fd6"}
ON_FILL = {"#ffffff"}
LIGHT_BG = (0.85, 0.865, 0.88)
LCARS_KEYS.update(LCARS.values())
for _p in list(CRT_PALETTES.values()) + [LCD, NEON, PUNK, RADAR, FIELD, FIELD_COYOTE, NIXIE, VINTAGE, AVIATION]:
    LCARS_KEYS.update(v for v in _p.values() if isinstance(v, str))          # darkest Light panel text sits on (buttons, headers)
HEX_RE = re.compile(r"#[0-9a-fA-F]{6}\b")
FONT_PX_RE = re.compile(r"(font-size:\s*)(\d+(?:\.\d+)?)px")
WHITE_RE = re.compile(r"(color:\s*)white\b")


def _rgb(hexkey):
    return tuple(int(hexkey[i:i + 2], 16) / 255 for i in (1, 3, 5))


def _hex(r, g, b):
    return "#" + "".join(f"{max(0, min(255, round(v * 255))):02x}" for v in (r, g, b))


def _lum(rgb):
    def ch(c):
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (ch(c) for c in rgb)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a, b):
    la, lb = _lum(a), _lum(b)
    return (max(la, lb) + 0.05) / (min(la, lb) + 0.05)


def colour_role(key):
    if key in FIXED_COLOURS or key in LCARS_KEYS:
        return "fixed"
    if key in ON_FILL:
        return "onfill"
    if key in ACCENT_FILLS:
        return "afill"
    if key in ACCENT_LINES:
        return "aline"
    if key in FILL_COLOURS:
        return "fill"
    h, l, s = colorsys.rgb_to_hls(*_rgb(key))
    hue = h * 360
    if l < 0.45 and s < 0.45:
        return "surface"
    if l < 0.5:
        return "fill"
    if s < 0.3 or l > 0.9 or (s < 0.45 and 195 <= hue <= 235):
        return "text"
    return "status"


class Theme:
    def __init__(self, mode="dark", accent="blue", size="normal", system_dark=True):
        self.choice = mode if mode in THEME_MODES else "dark"
        self.mode = ({"system": "dark" if system_dark else "light"}.get(self.choice,
                                                                         self.choice))
        self.accent = accent if accent in THEME_ACCENTS else "blue"
        self.size = size if size in TEXT_SIZES else "normal"
        self.scale = TEXT_SIZES[self.size][1]
        self.cache, self.reverse = {}, {}

    @property
    def identity(self):
        return self.mode == "dark" and self.accent == "blue"

    def colour(self, key):
        """Theme value of one colour key ('#rrggbb'); anything else unchanged."""
        if not isinstance(key, str) or not HEX_RE.fullmatch(key.strip()):
            return key
        key = key.strip().lower()
        out = self.cache.get(key)
        if out is None:
            out = key if self.identity else self.transform(key)
            self.cache[key] = out
            self.reverse.setdefault(out, key)
        return out

    def transform(self, key):
        role = colour_role(key)
        rgb = _rgb(key)
        if self.mode == "night":
            return self.night(rgb, role)
        if self.mode == "lcars":
            return self.lcars(rgb, role)
        if self.mode in CRT_PALETTES:
            if role == "fixed" and key in LCARS_KEYS:           # the frames' own colours
                return key
            return self.crt(rgb, role, CRT_PALETTES[self.mode]["hue"])
        if self.mode == "lcd":
            return self.lcd(rgb, role)
        if self.mode == "neon":
            return self.neon(rgb, role)
        if self.mode == "punk":
            return self.punk(rgb, role)
        if self.mode in ("radar", "field", "nixie", "vintage", "aviation"):
            return getattr(self, "look_" + self.mode)(rgb, role)
        if self.mode == "field_coyote":
            return self.look_field_coyote(rgb, role)
        h, l, s = colorsys.rgb_to_hls(*rgb)
        hue = h * 360
        if self.accent != "blue" and (role in ("afill", "aline")
                                      or (role in ("surface", "text") and 195 <= hue <= 235)):
            hue = (hue + THEME_ACCENTS[self.accent][1] - 210) % 360
            if role in ("surface", "text"):
                s *= 0.55
            elif role == "afill":
                # Same brightness as the blue it replaces, so white text stays readable
                # (green, teal and amber are much brighter than blue at equal lightness).
                target = _lum(rgb)
                while l > 0.05 and _lum(colorsys.hls_to_rgb(hue / 360, l, s)) > target:
                    l -= 0.01
        if self.mode == "light":
            if role == "surface":
                l = max(0.6, min(0.985, 0.97 - (l - 0.09) * 0.9))
                s *= 0.7
            elif role == "text":
                l = min(0.34, (1 - l) * 1.3)
                s = min(s, 0.5)
            elif role in ("status", "aline"):
                s = max(s, 0.55) if s > 0.2 else s
                target = 4.5 if role == "status" else 3.0
                while l > 0.05 and contrast(colorsys.hls_to_rgb(hue / 360, l, s),
                                            LIGHT_BG) < target:
                    l -= 0.01
        return _hex(*colorsys.hls_to_rgb(hue / 360, l, s))

    @staticmethod
    def night(rgb, role):
        """Night: every colour becomes a shade of red by its brightness."""
        y = _lum(rgb)
        if role == "surface":
            l, s = 0.42 * y ** 0.5, 0.55
        elif role in ("fill", "afill"):
            l, s = 0.40 * y ** 0.5, 0.7
        else:
            l, s = 0.25 + 0.25 * y ** 0.5, 1.0
        return _hex(*colorsys.hls_to_rgb(0, l, s))

    @staticmethod
    def lcars(rgb, role):
        """LCARS (v1.2.2): black panels, warm peach text, orange accent blocks, pastel buttons with black
        text, and status colours brightened but keeping their hue (green good, amber, red, cyan)."""
        h, l, s = colorsys.rgb_to_hls(*rgb)
        hue = h * 360
        if role == "surface":
            hue, l, s = 28, max(0.0, l * 0.55 - 0.02), s * 0.3
        elif role == "text":
            hue, l, s = 32, 0.42 + 0.45 * l, 1.0 if l > 0.8 else 0.4 + 0.6 * l
        elif role == "onfill":
            return "#000000"
        elif role == "afill":
            hue, l, s = 31, 0.5 + 0.45 * l, 1.0
        elif role == "aline":
            if hue < 200:                         # cyan keeps meaning "control channel / information"
                l, s = max(l, 0.7), min(s, 0.85)
            else:
                hue, l, s = 278, 0.62 + 0.2 * l, 0.55
        elif role == "fill":
            if s < 0.25 or l < 0.16:
                hue, l, s = 30, 0.62, 0.35          # greys and very dark fills become tan blocks
            else:
                l, s = 0.68, 0.6
        elif role == "status":
            l, s = max(l, 0.66), min(1.0, max(s, 0.55))
        return _hex(*colorsys.hls_to_rgb(hue / 360, l, s))

    @staticmethod
    def crt(rgb, role, phosphor):
        """CRT (v1.2.3): a black screen and one phosphor colour (green or amber). Selected tabs and pressed
        buttons are inverse video. v1.2.10: strictly monochrome: status colours, coloured buttons, lines, the
        Scanner Screen mirror and the other fixed colours become shades of the phosphor too."""
        h, l, s = colorsys.rgb_to_hls(*rgb)
        hue = h * 360

        def shade(target, sat=0.9):              # the phosphor colour with this luminance
            lo, hi = 0.0, 1.0
            for _ in range(24):
                mid = (lo + hi) / 2
                if _lum(colorsys.hls_to_rgb(phosphor / 360, mid, sat)) < target:
                    lo = mid
                else:
                    hi = mid
            return _hex(*colorsys.hls_to_rgb(phosphor / 360, (lo + hi) / 2, sat))

        if role == "surface":
            hue, l, s = phosphor, max(0.0, l * 0.35 - 0.01), 0.5
        elif role in ("text", "onfill"):
            # As bright as the original (dim text stays dimmer than normal text), in the phosphor colour.
            return shade(0.12 + 0.7 * (_lum(rgb) if role == "text" else 1.0))
        elif role == "afill":
            hue, l, s = phosphor, 0.55, 1.0
        elif role == "aline":
            hue, l, s = phosphor, (0.6 if hue < 200 else 0.45), 0.9
        elif role == "fill":
            hue, l, s = phosphor, (0.12 if s < 0.25 else 0.17), 0.6     # coloured buttons a touch brighter
        elif role == "status":
            return shade(max(0.45, _lum(rgb)), 1.0)                      # bright phosphor, readable on the panels
        elif role == "fixed":
            return shade(_lum(rgb))                    # same brightness, so contrasts stay as they were
        else:
            hue = phosphor
        return _hex(*colorsys.hls_to_rgb(hue / 360, l, s))

    @staticmethod
    def lcd(rgb, role):
        """LCD (v1.2.3): a grey-green unlit LCD with dark segment text; buttons and tabs are dark keys with
        light text; status colours are dark shades of their own hue, readable on the LCD."""
        h, l, s = colorsys.rgb_to_hls(*rgb)
        hue = h * 360
        if role == "surface":
            hue, l, s = LCD["hue"], max(0.55, min(0.78, 0.74 - (l - 0.09) * 0.45)), 0.2
        elif role == "text":
            hue, l, s = 95, 0.06 + (1 - l) * 0.34, 0.3
        elif role == "onfill":
            return LCD["light"]
        elif role == "aline" and hue < 200:      # cyan: a dark teal, still "control channel / information"
            s = 0.7
            l = 0.3
            while l > 0.05 and contrast(colorsys.hls_to_rgb(hue / 360, l, s), _rgb(LCD["panel"])) < 4.6:
                l -= 0.01
        elif role in ("afill", "aline"):
            hue, l, s = 95, 0.2 if role == "afill" else 0.3, 0.28
        elif role == "fill":
            l, s = 0.26, (0.45 if s >= 0.25 else 0.1)
            while l > 0.05 and contrast(_rgb(LCD["light"]), colorsys.hls_to_rgb(hue / 360, l, s)) < 4.6:
                l -= 0.01
        elif role == "status":
            s = max(s, 0.7)
            l = min(l, 0.4)
            while l > 0.05 and contrast(colorsys.hls_to_rgb(hue / 360, l, s), _rgb(LCD["panel"])) < 4.6:
                l -= 0.01
        return _hex(*colorsys.hls_to_rgb(hue / 360, l, s))

    @staticmethod
    def neon(rgb, role):
        """Neon (v1.2.3): deep purple panels, near-white text, hot pink and cyan neon accents, saturated
        buttons that keep their own hue under white text."""
        h, l, s = colorsys.rgb_to_hls(*rgb)
        hue = h * 360
        white = _rgb(NEON["white"])
        if role == "surface":
            hue, l, s = 262, 0.035 + l * 0.5, 0.5
        elif role == "text":
            hue, l, s = 275, 0.55 + 0.42 * l, 0.6
        elif role == "onfill":
            return NEON["white"]
        elif role in ("afill", "fill"):
            if role == "afill":
                hue = 322
            s = 0.9 if (role == "afill" or s >= 0.25) else 0.35
            if role == "fill" and s < 0.5:
                hue = 262
            l = 0.42
            while l > 0.05 and contrast(white, colorsys.hls_to_rgb(hue / 360, l, s)) < 4.6:
                l -= 0.01
        elif role == "aline":
            if hue < 200:
                hue, l, s = 186, 0.57, 1.0
            else:
                hue, l, s = 315, 0.63, 1.0
        elif role == "status":
            l, s = max(l, 0.62), 1.0
        return _hex(*colorsys.hls_to_rgb(hue / 360, l, s))

    @staticmethod
    def punk(rgb, role):
        """Punk (v1.2.4): a blue-green sci-fi HUD: near-black teal panels, pale green text, bright green selected
        tabs with dark text, saturated buttons that keep their own hue under white text."""
        h, l, s = colorsys.rgb_to_hls(*rgb)
        hue = h * 360
        white = _rgb(PUNK["white"])
        if role == "surface":
            hue, l, s = 178, 0.025 + l * 0.42, 0.6
        elif role == "text":
            hue, l, s = 150, 0.52 + 0.42 * l, 0.75
        elif role == "onfill":
            return PUNK["white"]
        elif role == "afill":                       # bright green blocks with dark text, like a HUD's keys
            return PUNK["green"]
        elif role == "fill":
            if s < 0.25:
                hue, s = 190, 0.6
            else:
                s = 0.9
            l = 0.42
            while l > 0.05 and contrast(white, colorsys.hls_to_rgb(hue / 360, l, s)) < 4.6:
                l -= 0.01
        elif role == "aline":
            if hue < 200:
                hue, l, s = 190, 0.55, 1.0
            else:
                hue, l, s = 145, 0.55, 1.0
        elif role == "status":
            l, s = max(l, 0.62), 1.0
        return _hex(*colorsys.hls_to_rgb(hue / 360, l, s))

    # ---- v1.2.8: Radar, Field radio, Nixie, Vintage receiver, Glass cockpit ----------------------------------
    @staticmethod
    def _darken_for(hue, l, s, against, minimum=4.6, step=-0.01):
        """Lower (or, with a positive step, raise) the lightness until the colour reaches `minimum` contrast
        with `against`."""
        while 0.03 < l < 0.97 and contrast(colorsys.hls_to_rgb(hue / 360, l, s), _rgb(against)) < minimum:
            l += step
        return l

    @classmethod
    def _dark_theme(cls, rgb, role, surface, text, onfill, afill, fill_hue, line, lines_cyan=True):
        """Shared rules of the dark retro themes. surface=(hue, sat, base, factor), text=(hue, sat, base, factor)."""
        h, l, s = colorsys.rgb_to_hls(*rgb)
        hue = h * 360
        if role == "surface":
            hue, s, l = surface[0], surface[1], surface[2] + l * surface[3]
        elif role == "text":
            hue, s, l = text[0], text[1], text[2] + l * text[3]
        elif role == "onfill":
            return onfill
        elif role == "afill":
            return afill
        elif role == "fill":
            if s < 0.25:
                hue, s = fill_hue, 0.3
            else:
                s = 0.55
            l = cls._darken_for(hue, 0.3, s, onfill)
        elif role == "aline":
            if hue < 200 and lines_cyan:            # cyan keeps meaning "control channel / information"
                l, s = max(l, 0.6), min(1.0, max(s, 0.6))
            else:
                hue, s, l = line
        elif role == "status":
            l, s = max(l, 0.62), min(1.0, max(s, 0.6))
            panel = _hex(*colorsys.hls_to_rgb(surface[0] / 360, surface[2] + 0.25 * surface[3], surface[1]))
            l = cls._darken_for(hue, l, s, panel, step=0.01)     # brighter until readable on the panels
        return _hex(*colorsys.hls_to_rgb(hue / 360, l, s))

    @classmethod
    def look_radar(cls, rgb, role):
        """Radar: a dark olive-green scope, pale green text, bright green selected tabs."""
        return cls._dark_theme(rgb, role, (140, 0.5, 0.02, 0.38), (152, 0.8, 0.45, 0.45), RADAR["mint"],
                               RADAR["green"], 150, (150, 0.7, 0.45))

    @classmethod
    def look_field(cls, rgb, role):
        """Field radio: olive drab panels, khaki text, amber selected tabs and readouts."""
        return cls._dark_theme(rgb, role, (72, 0.22, 0.10, 0.55), (50, 0.35, 0.5, 0.4), FIELD["khaki_hi"],
                               FIELD["amber"], 72, (50, 0.4, 0.62))

    @classmethod
    def look_field_coyote(cls, rgb, role):
        """Field radio in coyote brown: dark brown panels, sand text, amber selected tabs and readouts."""
        return cls._dark_theme(rgb, role, (32, 0.28, 0.09, 0.55), (40, 0.42, 0.52, 0.4), FIELD_COYOTE["khaki_hi"],
                               FIELD_COYOTE["amber"], 32, (40, 0.45, 0.64))

    @classmethod
    def look_nixie(cls, rgb, role):
        """Nixie: warm black panels and glowing orange text, like nixie tubes."""
        return cls._dark_theme(rgb, role, (20, 0.45, 0.02, 0.35), (26, 1.0, 0.42, 0.33), NIXIE["cream"],
                               NIXIE["orange"], 20, (22, 0.9, 0.5))

    @classmethod
    def look_aviation(cls, rgb, role):
        """Glass cockpit: black displays, white text, cyan for selected, magenta lines."""
        return cls._dark_theme(rgb, role, (215, 0.15, 0.0, 0.45), (210, 0.15, 0.55, 0.43), AVIATION["white"],
                               AVIATION["cyan"], 215, (310, 1.0, 0.63))

    @classmethod
    def look_vintage(cls, rgb, role):
        """Vintage receiver: cream panels, dark brown text, brass selected tabs, dark buttons with cream text."""
        h, l, s = colorsys.rgb_to_hls(*rgb)
        hue = h * 360
        cream = VINTAGE["cream"]
        if role == "surface":
            hue, s, l = 40, 0.45, max(0.78, min(0.93, 0.92 - (l - 0.09) * 0.45))
        elif role == "text":
            hue, s, l = 25, 0.5, 0.06 + (1 - l) * 0.34
        elif role == "onfill":
            return cream
        elif role == "afill":
            hue, s = 40, 0.6
            l = cls._darken_for(hue, 0.4, s, cream)
        elif role == "fill":
            if s < 0.25:
                hue, s = 30, 0.25
            else:
                s = 0.45
            l = cls._darken_for(hue, 0.32, s, cream)
        elif role == "aline":
            if hue < 200:
                s = 0.7
                l = cls._darken_for(hue, 0.3, s, VINTAGE["panel"])
            else:
                hue, s, l = 28, 0.45, 0.32
        elif role == "status":
            s = max(s, 0.7)
            l = cls._darken_for(hue, min(l, 0.38), s, VINTAGE["panel"])
        return _hex(*colorsys.hls_to_rgb(hue / 360, l, s))

    LCARS_ON_FILL = ("fill", "afill", "status")

    def block_rules(self):
        """How the framed themes treat one CSS rule (v1.2.3; LCARS as in 1.2.2)."""
        mode = self.mode
        if mode == "lcars":
            return {"on_fill": self.LCARS_ON_FILL, "on_fill_keys": LCARS_KEYS - {LCARS["black"], LCARS["dim"]},
                    "on_fill_text": "#000000", "panel_white": "#e9eef5", "radius": 11, "border": None,
                    "plain": (LCARS["periwinkle"], LCARS["periwinkle_hi"], LCARS["orange"])}
        if mode in CRT_PALETTES:
            c = CRT_PALETTES[mode]
            return {"on_fill": ("afill", "status"), "on_fill_keys": {c["bright"], c["mid"]},
                    "on_fill_text": "#000000", "panel_white": "#e9eef5", "radius": 0,
                    "border": c["mid"], "plain": (None, None, c["bright"])}
        if mode == "lcd":
            return {"on_fill": ("fill", "afill", "status"), "on_fill_keys": {LCD["ink"], LCD["key"], LCD["key_hi"]},
                    "on_fill_text": LCD["light"], "panel_white": "#e9eef5", "radius": 3,
                    "border": LCD["key"], "plain": (None, None, LCD["ink"])}
        if mode == "neon":
            return {"on_fill": (), "on_fill_keys": set(), "on_fill_text": None, "panel_white": None,
                    "radius": 8, "border": NEON["cyan"], "border_fill": NEON["pink"], "plain": (None, None, None)}
        if mode in ("radar", "field", "field_coyote", "nixie", "aviation"):
            fp = field_palette(mode)
            p = {"radar": (RADAR["green"], RADAR["dark"], 4, RADAR["dim"]),
                 "field": (fp["amber"], fp["black"], 3, fp["edge"]),
                 "field_coyote": (fp["amber"], fp["black"], 3, fp["edge"]),
                 "nixie": (NIXIE["orange"], NIXIE["dark"], 10, NIXIE["dim"]),
                 "aviation": (AVIATION["cyan"], AVIATION["black"], 2, AVIATION["bezel_hi"])}[mode]
            return {"on_fill": ("afill",), "on_fill_keys": {p[0]}, "on_fill_text": p[1], "panel_white": None,
                    "radius": p[2], "border": p[3], "border_fill": None, "plain": (None, None, p[0])}
        if mode == "vintage":
            return {"on_fill": ("fill", "afill", "status"), "on_fill_keys": {VINTAGE["brass_dark"]},
                    "on_fill_text": VINTAGE["cream"], "panel_white": "#e9eef5", "radius": 6,
                    "border": VINTAGE["brass_dark"], "border_fill": None, "plain": (None, None, VINTAGE["brass_dark"])}
        if mode == "punk":
            return {"on_fill": ("afill",), "on_fill_keys": {PUNK["green"]}, "on_fill_text": PUNK["dark"],
                    "panel_white": None, "radius": 2, "border": PUNK["cyan"], "border_fill": PUNK["green"],
                    "plain": (None, None, PUNK["green"])}
        return None

    def lcars_block(self, block, selector="", rules=None):
        """One CSS rule body (or one style attribute) for a framed theme: text on a coloured block gets the
        theme's block-text colour, white text on a panel gets the panel text colour, and buttons get the
        theme's corners and border (LCARS: black text on blocks, peach on panels, pill buttons)."""
        rules = rules or self.block_rules()
        bg = re.search(r"background(?:-color)?\s*:\s*(#[0-9a-fA-F]{6})\b", block)
        button = "QPushButton" in selector and "::" not in selector
        plain = bg and colour_role(bg.group(1).lower()) == "surface"
        if button and bg and ":disabled" not in selector and plain:
            normal, hover, pressed = rules["plain"]
            colour = (pressed if ":pressed" in selector or ":checked" in selector
                      else hover if ":hover" in selector else normal)
            if colour:
                block = block[:bg.start(1)] + colour + block[bg.end(1):]
                bg = re.search(r"background(?:-color)?\s*:\s*(#[0-9a-fA-F]{6})\b", block)
        on_fill = bool(bg) and (colour_role(bg.group(1).lower()) in rules["on_fill"]
                                or bg.group(1).lower() in rules["on_fill_keys"])
        text_on_fill = rules["on_fill_text"]

        def colour(m):
            key = m.group(2).lower()
            if on_fill and text_on_fill and colour_role(key) in ("text", "onfill", "surface"):
                return m.group(1) + text_on_fill
            if not on_fill and key == "#ffffff" and rules["panel_white"]:
                return m.group(1) + rules["panel_white"]
            return m.group()
        block = re.sub(r"((?<![-\w])color\s*:\s*)(#[0-9a-fA-F]{6})\b", colour, block)
        if on_fill and text_on_fill and selector and not re.search(r"(?<![-\w])color\s*:", block):
            block = block.rstrip().rstrip(";") + f"; color:{text_on_fill};"
        if button:
            radius = f"border-radius:{rules['radius']}px"
            if re.search(r"border-radius\s*:", block):
                block = re.sub(r"border-radius\s*:\s*[^;}]+", radius, block)
            else:
                block = block.rstrip().rstrip(";") + f"; {radius};"
            border = rules.get("border")
            if border and ":disabled" not in selector:
                if bg and not plain and rules.get("border_fill"):
                    border = rules["border_fill"]
                line = f"border:1px solid {border}"
                if re.search(r"(?<![-\w])border\s*:", block):
                    block = re.sub(r"(?<![-\w])border\s*:\s*[^;}]+", line, block)
                else:
                    block = block.rstrip().rstrip(";") + f"; {line};"
        return block

    def lcars_css(self, text):
        rules = self.block_rules()
        if "{" in text:
            return re.sub(r"([^{}]*)\{([^{}]*)\}",
                          lambda m: m.group(1) + "{" + self.lcars_block(m.group(2), m.group(1), rules) + "}", text)
        if "style=" in text:
            return re.sub(r"(style\s*=\s*)(['\"])(.*?)\2",
                          lambda m: m.group(1) + m.group(2) + self.lcars_block(m.group(3), "", rules) + m.group(2),
                          text)
        if "<" in text:                       # rich text: <font color=…> and friends stay as they are
            return text
        return self.lcars_block(text, "", rules)

    def css(self, text):
        if not isinstance(text, str):
            return text
        if not self.identity:
            text = WHITE_RE.sub(lambda m: m.group(1) + "#ffffff", text)
        if self.mode in FRAME_MODES:
            text = self.lcars_css(text)
        # Always through colour(), so the colours in use are known for a change.
        text = HEX_RE.sub(lambda m: self.colour(m.group()), text)
        if self.scale != 1.0:
            text = FONT_PX_RE.sub(
                lambda m: f"{m.group(1)}{max(7, round(float(m.group(2)) * self.scale))}px",
                text)
        return text


THEME = Theme()


def theme_hex(key):
    return THEME.colour(key)


def th(css):
    """A stylesheet in the current theme."""
    return THEME.css(css)


# ---- v0.1.43: following SDS100 Monitor's theme ------------------------------------------------------------------
MONITOR_SETTINGS = Path.home() / ".config" / "SDS100Monitor" / "Monitor110.conf"


def monitor_theme(path=None):
    """SDS100 Monitor's saved appearance: {'mode', 'accent', 'size', 'scanlines'} from its settings file (an INI
    file written by QSettings, [theme] section), or None when the Monitor hasn't saved one."""
    try:
        lines = Path(path or MONITOR_SETTINGS).read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return None
    section, values = None, {}
    for line in lines:
        line = line.strip()
        if line.startswith("["):
            section = line[1:-1].strip()
        elif section == "theme" and "=" in line:
            key, _, value = line.partition("=")
            values[key.strip()] = value.strip().strip('"')
    if "mode" not in values:
        return None
    return {"mode": values["mode"] if values["mode"] in THEME_MODES else "dark",
            "accent": values.get("accent") if values.get("accent") in THEME_ACCENTS else "blue",
            "size": values.get("size") if values.get("size") in TEXT_SIZES else "normal",
            "scanlines": values.get("scanlines", "true").lower() != "false"}


KDE_GLOBALS = Path.home() / ".config" / "kdeglobals"


def kde_window_lightness(path=None):
    """Lightness (0-255) of KDE's window background from ~/.config/kdeglobals, or None.
    Qt 6 programs don't always get KDE's palette on Plasma 5, so it's read directly."""
    try:
        section = None
        for line in Path(path or KDE_GLOBALS).read_text(encoding="utf-8", errors="replace").splitlines():
            line = line.strip()
            if line.startswith("["):
                section = line
            elif section == "[Colors:Window]" and line.startswith("BackgroundNormal="):
                r, g, b = (int(x) for x in line.split("=", 1)[1].split(",")[:3])
                return (max(r, g, b) + min(r, g, b)) / 2
    except (OSError, ValueError):
        pass
    return None


def system_is_dark(palette_lightness=None, path=None):
    """KDE's scheme if it can be read, otherwise the desktop palette's window lightness."""
    lightness = kde_window_lightness(path)
    if lightness is not None:
        return lightness < 128
    if isinstance(palette_lightness, (int, float)):
        return palette_lightness < 128
    return True


# Palette roles (Qt's QPalette.ColorRole names) → colour keys.
PALETTE = {
    "Window": "#171b22", "WindowText": "#e9eef5", "Base": "#1c2530", "AlternateBase": "#253140",
    "Text": "#e9eef5", "Button": "#293544", "ButtonText": "#e9eef5", "BrightText": "#ff9e91",
    "Highlight": "#2975b8", "HighlightedText": "#ffffff", "ToolTipBase": "#202d3d",
    "ToolTipText": "#edf5ff", "PlaceholderText": "#8392a6", "Link": "#8bd6f2", "LinkVisited": "#b48cf0",
    "Light": "#53647a", "Midlight": "#465c75", "Mid": "#40536b", "Dark": "#11161d", "Shadow": "#0d1117",
}
DISABLED_TEXT = "#718094"

# Named colours for the few places that colour text themselves.
MUTED, WARN, OK, HEADING, ACCENT_BUTTON = "#8392a6", "#ff9e91", "#7ee3a5", "#a5bdd2", "#2167b1"

# The application stylesheet: SDS100 Monitor's main stylesheet, without its fixed font size (text size is
# applied to the application font here), plus the widgets this program uses that the Monitor doesn't.
STYLESHEET = """
QWidget { background:#171b22; color:#e9eef5; }
QMainWindow::separator { background:#263448; width:5px; height:5px; }
QMenuBar { background:#171b22; }
QMenuBar::item { background:transparent; padding:5px 10px; border-radius:4px; }
QMenuBar::item:selected { background:#2975b8; color:#ffffff; }
QPushButton { background:#293544; border:1px solid #53647a; border-radius:5px; padding:6px 12px; }
QPushButton:hover { background:#3d536b; }
QPushButton:pressed { background:#245b91; color:#ffffff; }
QPushButton:default { border:2px solid #69b8ef; }
QPushButton:disabled { background:#202832; color:#718094; border-color:#40536b; }
QLineEdit, QTextEdit, QPlainTextEdit, QTextBrowser, QComboBox, QSpinBox, QDoubleSpinBox, QDateEdit {
    background:#1c2530; border:1px solid #53647a; border-radius:4px; padding:3px;
    selection-background-color:#2975b8; selection-color:#ffffff; }
QLineEdit:focus, QTextEdit:focus, QPlainTextEdit:focus, QComboBox:focus, QSpinBox:focus,
QDoubleSpinBox:focus { border:1px solid #69b8ef; }
QLineEdit:disabled, QComboBox:disabled, QSpinBox:disabled { color:#718094; }
QComboBox { combobox-popup:0; }
QComboBox QAbstractItemView { background:#202d3d; border:1px solid #567c9f;
    selection-background-color:#2975b8; selection-color:#ffffff; }
QTableWidget, QTableView, QTreeWidget, QTreeView, QListWidget, QListView {
    background:#1c2530; alternate-background-color:#253140; gridline-color:#405066;
    border:1px solid #40536b; selection-background-color:#2975b8; selection-color:#ffffff; }
QHeaderView::section { background:#35445a; padding:5px; border:0; border-right:1px solid #465c75;
    border-bottom:1px solid #465c75; }
QTableCornerButton::section { background:#35445a; border:0; }
QProgressBar { background:#283341; border:1px solid #53647a; border-radius:4px; text-align:center; }
QProgressBar::chunk { background:#55b98b; }
QGroupBox { border:1px solid #465c75; border-radius:6px; margin-top:14px; padding-top:8px; }
QGroupBox::title { subcontrol-origin:margin; left:10px; padding:0 5px; color:#a5bdd2; font-weight:600; }
QTabWidget::pane { border:1px solid #465c75; border-radius:4px; top:-1px; }
QTabBar { background:#171b22; qproperty-drawBase:0; }
QTabBar::tab { background:#263448; color:#c8d7e8; border:1px solid #465c75;
    border-bottom:3px solid #465c75; border-top-left-radius:8px; border-top-right-radius:8px;
    padding:7px 16px; margin:3px 3px 0 0; font-weight:600; }
QTabBar::tab:hover:!selected { background:#364e69; color:#edf5ff; border-color:#6d9fc6;
    border-bottom-color:#6d9fc6; }
QTabBar::tab:selected { background:#245b91; color:#ffffff; border:1px solid #69b8ef;
    border-bottom:3px solid #76d5f4; font-weight:700; }
QTabBar::tab:disabled { color:#718094; background:#202832; }
QSplitter::handle { background:#426789; }
QSplitter::handle:hover { background:#69a8d6; }
QMenu { background-color:#202d3d; color:#edf5ff; border:2px solid #567c9f; border-radius:7px; padding:6px; }
QMenu::item { background:transparent; padding:7px 30px 7px 14px; margin:2px 3px; border-radius:5px; }
QMenu::item:selected:enabled { background:#2975b8; color:#ffffff; border-left:4px solid #85dcff;
    padding-left:10px; font-weight:700; }
QMenu::item:disabled { color:#8392a6; }
QMenu::separator { height:1px; background:#51637a; margin:6px 10px; }
QDockWidget { border:1px solid #40536b; }
QDockWidget::title { background:#25354a; color:#eaf4ff; padding:7px 10px; font-weight:700; }
QToolTip { background:#202d3d; color:#edf5ff; border:1px solid #567c9f; padding:4px; }
QStatusBar { background:#171b22; }
QStatusBar::item { border:0; }
QScrollBar:vertical, QScrollBar:horizontal { background:#1c2530; border:0; }
QScrollBar::handle { background:#465c75; border-radius:4px; min-height:24px; min-width:24px; }
QScrollBar::handle:hover { background:#6d9fc6; }
QScrollBar::add-line, QScrollBar::sub-line { width:0; height:0; }
"""


def stylesheet(theme=None):
    return (theme or THEME).css(STYLESHEET)


def palette_colours(theme=None):
    """{role name: '#rrggbb'} for QPalette, plus 'Disabled' for disabled text."""
    t = theme or THEME
    colours = {role: t.colour(key) for role, key in PALETTE.items()}
    colours["Disabled"] = t.colour(DISABLED_TEXT)
    return colours


def resolve(mode, accent, size, palette_lightness=None, kde_path=None):
    """A Theme from saved preferences (bad values fall back to the defaults)."""
    return Theme(mode, accent, size, system_is_dark(palette_lightness, kde_path))


def set_css(widget, css):
    """setStyleSheet() through the theme; the original is kept so a theme change can re-apply it."""
    try:
        widget.setProperty("themeCss", css)
    except (AttributeError, TypeError):
        pass
    widget.setStyleSheet(th(css))


def reapply(widgets):
    """Re-apply set_css() styles after a theme change."""
    for widget in widgets:
        try:
            css = widget.property("themeCss")
        except (AttributeError, TypeError, RuntimeError):
            continue
        if isinstance(css, str):
            widget.setStyleSheet(th(css))


COMBO_ROWS = 20


def fit_combo(widget):
    """Up to COMBO_ROWS rows in a dropdown's list; the rest scroll (v0.1.26)."""
    if type(widget).__name__ == 'QComboBox' or any(c.__name__ == 'QComboBox' for c in type(widget).__mro__):
        try:
            if widget.maxVisibleItems() < COMBO_ROWS:
                widget.setMaxVisibleItems(COMBO_ROWS)
        except (AttributeError, RuntimeError):
            pass


_COMBO_ROWS_CLASSES = {}


def ComboRows(parent, QObject=None, QEvent=None):
    """An event filter giving every dropdown made after the theme is applied the same row limit (v0.1.26).
    v0.1.44: made from the QObject and QEvent the caller passes (the ones it was imported with: the real Qt,
    or the tests' stand-in), not the ones there when this module was first imported. None without PyQt6."""
    if QObject is None or QEvent is None:
        try:
            from PyQt6.QtCore import QObject, QEvent
        except ImportError:               # tests without PyQt6
            return None
    cls = _COMBO_ROWS_CLASSES.get(QObject)
    if cls is None:
        def eventFilter(self, obj, event):
            if event.type() == QEvent.Type.Polish:
                fit_combo(obj)
            return False
        cls = _COMBO_ROWS_CLASSES[QObject] = type("ComboRows", (QObject,), {"eventFilter": eventFilter})
    return cls(parent)
