"""Canvas-drawn UI kit: "Stealth Co-Pilot" design system in one module.

Tkinter's stock widgets cannot be themed beyond flat colours, so every control
that needs to look modern (rounded cards, hover-animated buttons, rings,
segmented steppers, drop zones, toasts, skeletons) is drawn on a ``tk.Canvas``
here. ``main.py`` stays about the interview flow, not about pixels.

Design tokens live in ``THEMES`` (light + dark); ``apply_theme()`` swaps them in
one go. Fonts (Plus Jakarta Sans + JetBrains Mono) are bundled in
``assets/fonts`` and registered for this process only, so the app works offline.
"""
from __future__ import annotations

import math
import os
import time
import tkinter as tk
from tkinter import font as tkfont

from icons import draw_icon
from paths import resource_path

ICON_NAMES = {
    "file-text", "briefcase", "clipboard-check", "smartphone", "log-out", "sun",
    "moon", "upload-cloud", "history", "check", "circle-check", "arrow-right",
    "arrow-left", "chevron-right", "x", "minimize", "maximize", "plus",
}

# --------------------------------------------------------------- tokens
# CSS variables equivalent: light is the default, dark is its twin.
THEMES: dict[str, dict[str, str]] = {
    "light": {
        "BG": "#F7F8F5",          # page
        "BG_SOFT": "#FFFFFF",     # sidebar surface
        "PANEL": "#FFFFFF",       # cards / surface
        "PANEL_HIGH": "#EDF0E7",  # pressed / tinted
        "PANEL_HOVER": "#E5E9DD",
        "FIELD": "#FFFFFF",
        "LINE": "#E6E9E0",        # border
        "LINE_SOFT": "#EEF1E8",
        "TEXT": "#0E1409",
        "TEXT_DIM": "#39432F",
        "MUTED": "#5B6553",
        "ACCENT": "#C6F432",      # brand lime
        "ACCENT_BRIGHT": "#D8FF63",
        "ACCENT_INK": "#0E1409",  # text on lime
        "ACCENT_TEXT": "#3F6212", # lime text on light bg (brand-deep)
        "ACCENT_SOFT": "#EDF9CF",
        "SUCCESS": "#16A34A",
        "INFO": "#2563EB",
        "INFO_SOFT": "#EFF5FF",
        "WARN": "#B45309",
        "WARN_SOFT": "#FFF8E8",
        "DANGER": "#DC2626",
        "DANGER_SOFT": "#FEF2F2",
        "SELECT": "#E3F7B5",
        "SELECT_FG": "#0E1409",
        "BLUE": "#2563EB",
        "BLUE_SOFT": "#BFDBFE",
    },
    "dark": {
        "BG": "#0B0E08",
        "BG_SOFT": "#12170D",
        "PANEL": "#12170D",
        "PANEL_HIGH": "#1A2113",
        "PANEL_HOVER": "#232D19",
        "FIELD": "#0F140A",
        "LINE": "#222A1A",
        "LINE_SOFT": "#1A2114",
        "TEXT": "#F1F5EA",
        "TEXT_DIM": "#C6CFBC",
        "MUTED": "#9AA58F",
        "ACCENT": "#C6F432",
        "ACCENT_BRIGHT": "#D8FF63",
        "ACCENT_INK": "#0E1409",
        "ACCENT_TEXT": "#C6F432",
        "ACCENT_SOFT": "#1D260F",
        "SUCCESS": "#4ADE80",
        "INFO": "#7CB2FF",
        "INFO_SOFT": "#132032",
        "WARN": "#F5C451",
        "WARN_SOFT": "#2A2110",
        "DANGER": "#F87171",
        "DANGER_SOFT": "#2C1418",
        "SELECT": "#26320F",
        "SELECT_FG": "#F1F5EA",
        "BLUE": "#60A5FA",
        "BLUE_SOFT": "#93C5FD",
    },
}

RADIUS_CARD = 12
RADIUS_CONTROL = 10
RADIUS_PILL = 999
SPACING = (4, 8, 12, 16, 24, 32)

_THEME = "light"


def theme_name() -> str:
    return _THEME


def is_dark() -> bool:
    return _THEME == "dark"


def apply_theme(name: str) -> str:
    """Swap the token set. Widgets already on screen keep their colours, so the
    caller rebuilds the window afterwards (``main`` re-renders the same step)."""
    global _THEME
    name = name if name in THEMES else "light"
    _THEME = name
    globals().update(THEMES[name])
    return name


globals().update(THEMES[_THEME])

_SCALE = 1.0
_fonts: dict[tuple, tkfont.Font] = {}
_family: str | None = None
_mono: str | None = None
_motion: bool | None = None


def set_scale(value: float) -> None:
    global _SCALE
    _SCALE = max(0.85, min(2.5, value))


def scale() -> float:
    return _SCALE


def S(px: float) -> int:
    """Design pixel -> device pixel, so the layout holds at any Windows scaling."""
    return max(1, int(round(px * _SCALE)))


def motion_enabled() -> bool:
    """Respect Windows reduced-motion ("Show animations") and an env override."""
    global _motion
    override = os.environ.get("COPILOT_REDUCED_MOTION", "").strip().lower()
    if override in {"1", "true", "yes", "on"}:
        return False
    if override in {"0", "false", "no", "off"}:
        return True
    if _motion is not None:
        return _motion
    _motion = True
    if os.name == "nt":
        try:
            import ctypes

            enabled = ctypes.c_int(1)
            # SPI_GETCLIENTAREAANIMATION: 0 when "Show animations" is off.
            if ctypes.windll.user32.SystemParametersInfoW(0x1042, 0,
                                                          ctypes.byref(enabled), 0):
                _motion = bool(enabled.value)
        except Exception:  # noqa: BLE001
            pass
    return _motion


def enable_dpi_awareness() -> float:
    """Crisp text on scaled displays; returns the display scale (1.0 = 96 DPI)."""
    if os.name != "nt":
        return 1.0
    try:
        import ctypes

        try:
            ctypes.windll.shcore.SetProcessDpiAwareness(2)
        except Exception:  # noqa: BLE001 - older Windows builds
            ctypes.windll.user32.SetProcessDPIAware()
        try:
            return max(1.0, ctypes.windll.user32.GetDpiForSystem() / 96.0)
        except Exception:  # noqa: BLE001
            return 1.0
    except Exception:  # noqa: BLE001
        return 1.0


def _pick_family() -> str:
    global _family
    if _family is None:
        available = set(tkfont.families())
        for name in ("Plus Jakarta Sans", "Segoe UI Variable Text", "Segoe UI",
                     "Helvetica Neue", "Arial"):
            if name in available:
                _family = name
                break
        else:
            _family = "TkDefaultFont"
    return _family


def _pick_mono() -> str:
    global _mono
    if _mono is None:
        available = set(tkfont.families())
        for name in ("JetBrains Mono", "Cascadia Mono", "Consolas", "Courier New"):
            if name in available:
                _mono = name
                break
        else:
            _mono = "TkFixedFont"
    return _mono


BUNDLED_FONTS = (
    "PlusJakartaSans-Regular.ttf", "PlusJakartaSans-Medium.ttf",
    "PlusJakartaSans-SemiBold.ttf", "PlusJakartaSans-Bold.ttf",
    "JetBrainsMono-Regular.ttf", "JetBrainsMono-Medium.ttf",
    "JetBrainsMono-SemiBold.ttf", "JetBrainsMono-Bold.ttf",
)
_role_families: dict[str, tuple[str, str]] | None = None


def load_fonts() -> int:
    """Register the bundled UI + mono fonts for this process only (offline-safe)."""
    if os.name != "nt":
        return 0
    try:
        import ctypes
    except Exception:  # noqa: BLE001
        return 0
    folder = resource_path("assets/fonts")
    added = 0
    for name in BUNDLED_FONTS:
        path = folder / name
        if not path.exists():
            continue
        try:
            added += ctypes.windll.gdi32.AddFontResourceExW(str(path), 0, 0)
        except Exception:  # noqa: BLE001 - a missing font just means fallback
            pass
    return added


def _role_map() -> dict[str, tuple[str, str]]:
    """weight keyword -> (family, tk weight). Static weights register as their
    own families on Windows ("Plus Jakarta Sans Medium", ...)."""
    global _role_families
    if _role_families is None:
        available = set(tkfont.families())
        base = "Plus Jakarta Sans" if "Plus Jakarta Sans" in available else _pick_family()

        def pick(medium_name: str, fallback_weight: str) -> tuple[str, str]:
            if medium_name in available:
                return medium_name, "normal"
            return base, fallback_weight

        if base == "Plus Jakarta Sans":
            _role_families = {
                "normal": ("Plus Jakarta Sans", "normal"),
                "medium": pick("Plus Jakarta Sans Medium", "normal"),
                "semibold": pick("Plus Jakarta Sans SemiBold", "bold"),
                "bold": pick("Plus Jakarta Sans", "bold"),
            }
        else:
            _role_families = {
                "normal": (base, "normal"),
                "medium": (base, "normal"),
                "semibold": (base, "bold"),
                "bold": (base, "bold"),
            }
    return _role_families


def font(size: float = 14, weight: str = "normal", mono: bool = False,
         slant: str = "roman") -> tkfont.Font:
    """Pixel-sized font (negative Tk size) so DPI scaling stays predictable."""
    key = (size, weight, mono, slant)
    cached = _fonts.get(key)
    if cached is None:
        if mono:
            family = _pick_mono()
            tk_weight = "bold" if weight in {"semibold", "bold"} else "normal"
        else:
            family, tk_weight = _role_map().get(weight, _role_map()["normal"])
        cached = tkfont.Font(family=family, size=-S(size), weight=tk_weight, slant=slant)
        _fonts[key] = cached
    return cached


load_fonts()


def _rgb(color: str) -> tuple[int, int, int]:
    color = color.lstrip("#")
    return int(color[0:2], 16), int(color[2:4], 16), int(color[4:6], 16)


def mix(first: str, second: str, amount: float) -> str:
    """Blend two hex colours; ``amount`` 0 -> first, 1 -> second."""
    amount = max(0.0, min(1.0, amount))
    a, b = _rgb(first), _rgb(second)
    return "#" + "".join(f"{round(x + (y - x) * amount):02X}" for x, y in zip(a, b))


def _parent_bg(parent) -> str:
    try:
        return parent.cget("bg")
    except Exception:  # noqa: BLE001 - ttk parents have no bg option
        return BG


def _alive(widget) -> bool:
    try:
        return bool(widget.winfo_exists())
    except tk.TclError:
        return False


def ease_out_cubic(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return 1 - (1 - t) ** 3


def fit_text(fnt: tkfont.Font, text: str, max_width: int) -> str:
    """Truncate with an ellipsis so long names never overflow their box."""
    if max_width <= 0 or fnt.measure(text) <= max_width:
        return text
    cut = text
    while len(cut) > 2 and fnt.measure(cut + "…") > max_width:
        cut = cut[:-1]
    return cut.rstrip() + "…"


def round_rect(canvas: tk.Canvas, x1, y1, x2, y2, radius, fill: str = "",
               outline: str = "", width: int = 1, tags=None, **kwargs):
    """Rounded rectangle: smoothed fill plus a crisp stroked path."""
    radius = max(1, min(radius, (x2 - x1) / 2, (y2 - y1) / 2))
    points = [
        x1 + radius, y1, x2 - radius, y1, x2 - radius, y1, x2, y1,
        x2, y1 + radius, x2, y2 - radius, x2, y2 - radius, x2, y2,
        x2 - radius, y2, x1 + radius, y2, x1 + radius, y2, x1, y2,
        x1, y2 - radius, x1, y1 + radius, x1, y1 + radius, x1, y1,
        x1 + radius, y1,
    ]
    kwargs.setdefault("splinesteps", 20)
    extra = {"tags": tags} if tags else {}
    first = None
    if fill:
        first = canvas.create_polygon(points, smooth=True, fill=fill, outline="",
                                     **kwargs, **extra)
    if outline and width:
        ox1, oy1 = int(round(x1)), int(round(y1))
        ox2, oy2 = int(round(x2)) - 1, int(round(y2)) - 1
        d = radius * 2
        arcs = (
            (ox1, oy1, ox1 + d, oy1 + d, 90),
            (ox2 - d, oy1, ox2, oy1 + d, 0),
            (ox2 - d, oy2 - d, ox2, oy2, 270),
            (ox1, oy2 - d, ox1 + d, oy2, 180),
        )
        for ax1, ay1, ax2, ay2, start in arcs:
            item = canvas.create_arc(ax1, ay1, ax2, ay2, start=start, extent=90,
                                     style="arc", outline=outline, width=width, **extra)
            if first is None:
                first = item
        edges = (
            (ox1 + radius, oy1, ox2 - radius, oy1),
            (ox2, oy1 + radius, ox2, oy2 - radius),
            (ox1 + radius, oy2, ox2 - radius, oy2),
            (ox1, oy1 + radius, ox1, oy2 - radius),
        )
        for ex1, ey1, ex2, ey2 in edges:
            item = canvas.create_line(ex1, ey1, ex2, ey2, fill=outline, width=width, **extra)
            if first is None:
                first = item
    return first


def label(parent, text: str = "", size: float = 14, color: str | None = None,
          weight: str = "normal", bg: str | None = None, mono: bool = False, **kwargs) -> tk.Label:
    return tk.Label(parent, text=text, bg=bg or _parent_bg(parent), fg=color or TEXT,
                    font=font(size, weight, mono=mono), **kwargs)


class Surface(tk.Canvas):
    """Canvas that redraws itself on resize and matches its parent background."""

    def __init__(self, parent, height: int = 0, width: int = 0, bg: str | None = None, **kwargs):
        super().__init__(parent, bg=bg or _parent_bg(parent), highlightthickness=0, bd=0, **kwargs)
        if height:
            self.configure(height=S(height))
        if width:
            self.configure(width=S(width))
        self.bind("<Configure>", self._on_resize)

    def _on_resize(self, _event=None):
        self.redraw()

    def redraw(self) -> None:  # pragma: no cover - overridden
        pass


class Button(Surface):
    """Rounded button: animated hover, icon slide, press scale, shimmer and a
    brand glow on primary actions. Supports a disabled-state tooltip."""

    def __init__(self, parent, text: str = "", command=None, variant: str = "primary",
                 icon: str = "", height: int = 40, radius: int = RADIUS_CONTROL,
                 size: float = 14, weight: str = "semibold", width: int | None = None,
                 padx: int = 18, bg: str | None = None, align: str = "center",
                 icon_slides: bool = False, tooltip: str = ""):
        super().__init__(parent, height=height, width=width or 0, bg=bg or _parent_bg(parent))
        self.text = text
        self.icon = icon
        self.command = command
        self.variant = variant
        self.radius = S(radius)
        self.font = font(size, weight)
        self.padx = S(padx)
        self.align = align
        self.icon_slides = icon_slides
        self.tooltip = tooltip
        self.enabled = True
        self._hover = 0.0
        self._press = 0.0
        self._focused = False
        self._pressed = False
        self._shimmer = None
        self._anim_job = None
        self._tip = None
        self._tip_job = None
        self.configure(cursor="hand2", takefocus=1, highlightthickness=0)
        if width is None:
            self.configure(width=self._natural_width())
        self.bind("<Enter>", self._on_enter)
        self.bind("<Leave>", self._on_leave)
        self.bind("<ButtonPress-1>", self._on_press)
        self.bind("<ButtonRelease-1>", self._on_release)
        self.bind("<FocusIn>", self._on_focus_in)
        self.bind("<FocusOut>", self._on_focus_out)
        self.bind("<Return>", lambda _e: self._invoke())
        self.bind("<space>", lambda _e: self._invoke())
        self.redraw()

    # ---------------------------------------------------------------- api
    def _caption(self) -> str:
        if self.icon and not self.text:
            return self.icon if self.icon not in ICON_NAMES else ""
        return self.text

    def _natural_width(self) -> int:
        text_w = self.font.measure(self.text) if self.text else 0
        icon_w = S(18) + (S(7) if self.text else 0) if self.icon else 0
        return text_w + icon_w + self.padx * 2 + S(6)

    def set_text(self, text: str) -> None:
        self.text = text
        self.redraw()

    def set_icon(self, icon: str) -> None:
        self.icon = icon
        self.redraw()

    def set_command(self, command) -> None:
        self.command = command

    def set_enabled(self, enabled: bool) -> None:
        was = self.enabled
        self.enabled = bool(enabled)
        self.configure(cursor="hand2" if enabled else "arrow")
        if not enabled:
            self._hover = 0.0
        if enabled and not was and motion_enabled():
            self._run_shimmer()
        self.redraw()

    def flash(self) -> None:
        self._animate_to(1.0)
        self.after(180, lambda: self._animate_to(0.0))

    # ------------------------------------------------------------ drawing
    def _is_primary(self) -> bool:
        return self.variant in {"primary", "accent"}

    def _colors(self):
        if not self.enabled:
            fill = mix(PANEL, MUTED, 0.16)
            return fill, fill, MUTED, fill
        if self._is_primary():
            fill, hover_fill, fg, outline = ACCENT, ACCENT_BRIGHT, ACCENT_INK, ACCENT
        elif self.variant == "secondary":
            fill, hover_fill, fg, outline = PANEL, PANEL_HIGH, TEXT, LINE
        elif self.variant == "ghost":
            fill, hover_fill, fg, outline = None, PANEL_HIGH, TEXT_DIM, ""
        elif self.variant == "danger":
            fill = DANGER_SOFT
            return (fill, mix(DANGER_SOFT, DANGER, 0.10), DANGER,
                    mix(LINE, DANGER, 0.22))
        else:
            fill, hover_fill, fg, outline = ACCENT_SOFT, mix(ACCENT_SOFT, ACCENT, 0.16), ACCENT_TEXT, mix(LINE, ACCENT, 0.30)
        fill = fill or _parent_bg(self.master)
        blend = mix(fill, hover_fill, self._hover)
        return blend, hover_fill, fg, outline

    def redraw(self) -> None:
        if not _alive(self):
            return
        self.delete("all")
        width = max(self.winfo_width(), S(24))
        height = max(self.winfo_height(), S(16))
        fill, _hover, fg, outline = self._colors()
        primary = self._is_primary() and self.enabled
        margin = S(3) if self._is_primary() else 0
        x1, y1 = margin + 0.5, margin + 0.5
        x2, y2 = width - margin - 0.5, height - margin - 0.5
        if self._pressed and self.enabled:
            inset = S(1)
            x1, y1, x2, y2 = x1 + inset, y1 + inset, x2 - inset, y2 - inset
        if primary:
            glow_strength = 0.42 + 0.33 * max(self._hover, 1.0 if self._focused else 0.0)
            glow = mix(_parent_bg(self.master), ACCENT, glow_strength)
            round_rect(self, S(1), S(1), width - S(1), height - S(1), self.radius + S(2),
                       fill="", outline=glow, width=S(3))
        round_rect(self, x1, y1, x2, y2, self.radius, fill=fill,
                   outline=outline or fill, width=1)

        if self._shimmer is not None:
            sw = S(20)
            x = x1 + self._shimmer * (x2 - x1 + sw) - sw
            skew = S(8)
            poly = [x, y1, x + sw, y1, x + sw - skew, y2, x - skew, y2]
            self.create_polygon(poly, fill=mix(fill, "#FFFFFF", 0.55), outline="")
        if self._focused and self.enabled:
            round_rect(self, x1 + 0.5, y1 + 0.5, x2 - 0.5, y2 - 0.5, self.radius - 1,
                       fill="", outline=ACCENT_TEXT if not primary else ACCENT_INK,
                       width=S(2))

        cy = (y1 + y2) / 2 + (S(1) if self._pressed else 0)
        slide = (S(4) * self._hover) if (self.icon_slides and self.enabled) else 0
        if self.icon and self.text:
            icon_w = S(18)
            gap = S(7)
            text_w = self.font.measure(self.text)
            total = icon_w + gap + text_w
            start = (x1 + x2) / 2 - total / 2
            if self.icon in ICON_NAMES:
                draw_icon(self, self.icon, start + icon_w / 2 + slide, cy, S(18), fg)
            else:
                self.create_text(start + icon_w / 2 + slide, cy, text=self.icon, fill=fg,
                                 font=font(15, "semibold"))
            self.create_text(start + icon_w + gap, cy, text=self.text, anchor="w",
                             fill=fg, font=self.font)
        elif self.icon and not self.text:
            if self.icon in ICON_NAMES:
                draw_icon(self, self.icon, (x1 + x2) / 2, cy, S(19), fg)
            else:
                self.create_text((x1 + x2) / 2, cy, text=self.icon, fill=fg,
                                 font=font(17, "semibold"))
        else:
            self.create_text((x1 + x2) / 2, cy, text=self.text, fill=fg, font=self.font)

    # --------------------------------------------------------- animations
    def _animate_to(self, target: float) -> None:
        if self._anim_job:
            try:
                self.after_cancel(self._anim_job)
            except Exception:  # noqa: BLE001
                pass
            self._anim_job = None
        start = self._hover
        if not motion_enabled():
            self._hover = target
            self.redraw()
            return

        def step(frame: int = 0) -> None:
            if not _alive(self):
                return
            progress = min(1.0, frame / 5)
            eased = ease_out_cubic(progress)
            self._hover = start + (target - start) * eased
            self.redraw()
            if progress < 1.0:
                self._anim_job = self.after(14, lambda: step(frame + 1))
            else:
                self._anim_job = None

        step()

    def _run_shimmer(self) -> None:
        def step(frame: int = 0) -> None:
            if not _alive(self):
                return
            progress = min(1.0, frame / 11)
            self._shimmer = progress
            self.redraw()
            if progress >= 1.0:
                self._shimmer = None
                self.redraw()
            else:
                self.after(24, lambda: step(frame + 1))

        step()

    # -------------------------------------------------------------- events
    def _on_enter(self, _event=None) -> None:
        if self.enabled:
            self._animate_to(1.0)
        if self.tooltip:
            self._tip_job = self.after(320, self._show_tip)

    def _on_leave(self, _event=None) -> None:
        self._pressed = False
        self._hide_tip()
        self._animate_to(0.0)

    def _on_press(self, _event=None) -> None:
        if not self.enabled:
            return
        self._pressed = True
        self.redraw()

    def _on_release(self, _event=None) -> None:
        was_pressed = self._pressed
        self._pressed = False
        self.redraw()
        if was_pressed and self.enabled:
            self._invoke()

    def _on_focus_in(self, _event=None) -> None:
        self._focused = True
        self.redraw()

    def _on_focus_out(self, _event=None) -> None:
        self._focused = False
        self.redraw()

    def _invoke(self) -> None:
        if self.enabled and self.command:
            self.command()

    def _show_tip(self) -> None:
        self._tip_job = None
        if not _alive(self) or not self.tooltip:
            return
        self._hide_tip()
        try:
            tip = tk.Toplevel(self)
            tip.overrideredirect(True)
            tip.configure(bg=LINE)
            holder = tk.Frame(tip, bg=LINE, padx=1, pady=1)
            holder.pack()
            tk.Label(holder, text=self.tooltip, bg=PANEL_HIGH, fg=TEXT,
                     font=font(12, "medium"), padx=S(10), pady=S(5)).pack()
            tip.update_idletasks()
            x = self.winfo_rootx()
            y = self.winfo_rooty() - tip.winfo_reqheight() - S(6)
            tip.geometry(f"+{x}+{y}")
            try:
                tip.attributes("-topmost", True)
            except tk.TclError:
                pass
            self._tip = tip
        except tk.TclError:
            self._tip = None

    def _hide_tip(self) -> None:
        if self._tip_job:
            try:
                self.after_cancel(self._tip_job)
            except Exception:  # noqa: BLE001
                pass
            self._tip_job = None
        if self._tip is not None:
            try:
                self._tip.destroy()
            except tk.TclError:
                pass
            self._tip = None


class Segmented(Surface):
    """Two-or-more option switch; replaces the stock Windows combobox."""

    def __init__(self, parent, options: tuple[str, ...], value: str | None = None,
                 command=None, height: int = 36, size: float = 12, pad: int = 3,
                 bg: str | None = None):
        self.options = tuple(options)
        self._value = value or self.options[0]
        self.command = command
        self.size = size
        self.pad = S(pad)
        self.font = font(size, "medium")
        self.seg_widths = [self.font.measure(option) + S(22) for option in self.options]
        super().__init__(parent, height=height, width=sum(self.seg_widths) + self.pad * 2,
                         bg=bg or _parent_bg(parent))
        self.height = S(height)
        self._hover_index = -1
        self.configure(cursor="hand2", takefocus=1)
        self.bind("<Motion>", self._on_motion)
        self.bind("<Leave>", lambda _e: self._set_hover(-1))
        self.bind("<Button-1>", self._on_click)
        self.redraw()

    def get(self) -> str:
        return self._value

    def set(self, value: str) -> None:
        if value in self.options:
            self._value = value
            self.redraw()

    def _segment_at(self, x: int) -> int:
        edge = self.pad
        for index, width in enumerate(self.seg_widths):
            if edge <= x <= edge + width:
                return index
            edge += width
        return -1

    def _set_hover(self, index: int) -> None:
        if index != self._hover_index:
            self._hover_index = index
            self.redraw()

    def _on_motion(self, event) -> None:
        self._set_hover(self._segment_at(event.x))

    def _on_click(self, event) -> None:
        index = self._segment_at(event.x)
        if index < 0:
            return
        chosen = self.options[index]
        if chosen == self._value:
            return
        self._value = chosen
        self.redraw()
        if self.command:
            self.command(chosen)

    def redraw(self) -> None:
        if not _alive(self):
            return
        self.delete("all")
        width = max(self.winfo_width(), sum(self.seg_widths) + self.pad * 2)
        height = max(self.winfo_height(), self.height)
        round_rect(self, 0.5, 0.5, width - 0.5, height - 0.5, S(10),
                   fill=FIELD, outline=LINE, width=1)
        edge = self.pad
        for index, option in enumerate(self.options):
            seg_w = self.seg_widths[index]
            active = option == self._value
            if active:
                round_rect(self, edge, self.pad, edge + seg_w, height - self.pad, S(8),
                           fill=PANEL_HIGH, outline=LINE, width=1)
            elif index == self._hover_index:
                round_rect(self, edge, self.pad, edge + seg_w, height - self.pad, S(8),
                           fill=mix(FIELD, PANEL_HIGH, 0.6), outline="", width=0)
            color = TEXT if active else TEXT_DIM
            self.create_text(edge + seg_w / 2, height / 2, text=option, fill=color,
                             font=self.font)
            edge += seg_w


class Card(Surface):
    """Rounded panel with a soft shadow; children go into ``card.body``."""

    def __init__(self, parent, pad: int = 18, radius: int = RADIUS_CARD, fill: str | None = None,
                 outline: str | None = None, autosize: bool = True, min_height: int = 0,
                 stretch: bool = False, bg: str | None = None):
        fill = fill or PANEL
        outline = outline or LINE
        super().__init__(parent, bg=bg or _parent_bg(parent))
        self.pad = S(pad)
        self.radius = S(radius)
        self.fill = fill
        self.outline = outline
        self.autosize = autosize
        self.stretch = stretch
        self.min_height = S(min_height)
        if min_height:
            self.configure(height=self.min_height)
        self.body = tk.Frame(self, bg=fill)
        self._window = self.create_window(self.pad + S(1), self.pad, anchor="nw", window=self.body)
        if autosize:
            self.body.bind("<Configure>", self._autosize)
        self.redraw()

    def _autosize(self, _event=None) -> None:
        wanted = max(self.body.winfo_reqheight() + self.pad * 2, self.min_height)
        if abs(wanted - self.winfo_height()) > 1:
            self.configure(height=wanted)

    def redraw(self) -> None:
        if not _alive(self):
            return
        self.delete("outline")
        width = max(self.winfo_width(), S(40))
        height = max(self.winfo_height(), S(40))
        shadow = mix(_parent_bg(self), "#0E1409", 0.07 if not is_dark() else 0.45)
        round_rect(self, S(1), S(2), width - S(1), height, self.radius, fill=shadow,
                   outline="", tags="outline")
        round_rect(self, 0.5, 0.5, width - S(2) - 0.5, height - S(3) - 0.5, self.radius,
                   fill=self.fill, outline=self.outline, width=1, tags="outline")
        self.tag_lower("outline")
        self.coords(self._window, self.pad + S(1), self.pad)
        self.itemconfigure(self._window, width=max(width - self.pad * 2 - S(2), S(40)))
        if self.stretch:
            self.itemconfigure(self._window, height=max(height - self.pad * 2 - S(2), S(40)))


class Entry(Surface):
    """Rounded single-line input: optional leading icon, 48px height, brand
    focus glow, 70% muted placeholder and a change callback."""

    def __init__(self, parent, placeholder: str = "", initial: str = "", height: int = 48,
                 radius: int = RADIUS_CONTROL, size: float = 16, bg: str | None = None,
                 icon: str = "", on_change=None, max_length: int | None = None):
        super().__init__(parent, height=height, bg=bg or _parent_bg(parent))
        self.radius = S(radius)
        self.placeholder = placeholder
        self.icon = icon
        self.on_change = on_change
        self.max_length = max_length
        self._clipping = False
        self._focused = False
        self.height = S(height)
        self.var = tk.StringVar(value=initial)
        self.entry = tk.Entry(self, textvariable=self.var, bg=FIELD, fg=TEXT,
                              insertbackground=ACCENT_TEXT, relief="flat", bd=0,
                              font=font(size), highlightthickness=0,
                              selectbackground=SELECT, selectforeground=SELECT_FG)
        self._window = self.create_window(S(14), self.height / 2, anchor="w", window=self.entry)
        self.entry.bind("<FocusIn>", self._on_focus_in)
        self.entry.bind("<FocusOut>", self._on_focus_out)
        self.var.trace_add("write", self._on_var_write)
        self.bind("<Button-1>", lambda _e: self.entry.focus_set())
        self._show_placeholder()
        self.redraw()

    def _on_var_write(self, *_args) -> None:
        if getattr(self, "_placeholder_active", False):
            return
        if self.max_length and not self._clipping:
            value = self.var.get()
            if len(value) > self.max_length:
                self._clipping = True
                self.var.set(value[:self.max_length])
                self._clipping = False
                return
        if self.on_change:
            self.on_change(self.get())

    def _show_placeholder(self) -> None:
        placeholder_color = mix(MUTED, FIELD, 0.30)  # muted at 70%
        if self.placeholder and not self.var.get():
            self.entry.configure(fg=placeholder_color)
            self.var.set(self.placeholder)
            self._placeholder_active = True
        else:
            self._placeholder_active = False
            self.entry.configure(fg=TEXT)

    def _on_focus_in(self, _event=None) -> None:
        self._focused = True
        if getattr(self, "_placeholder_active", False):
            self.var.set("")
            self.entry.configure(fg=TEXT)
            self._placeholder_active = False
        self.redraw()

    def _on_focus_out(self, _event=None) -> None:
        self._focused = False
        self._show_placeholder()
        self.redraw()

    def get(self) -> str:
        return "" if getattr(self, "_placeholder_active", False) else self.var.get().strip()

    def set(self, text: str) -> None:
        self._placeholder_active = False
        self.entry.configure(fg=TEXT)
        self.var.set(text)
        self.redraw()

    def focus(self) -> None:
        self.entry.focus_set()

    def redraw(self) -> None:
        if not _alive(self):
            return
        self.delete("bg")
        width = max(self.winfo_width(), S(60))
        height = max(self.winfo_height(), self.height)
        if self._focused:
            glow = mix(_parent_bg(self), ACCENT, 0.55)
            round_rect(self, 0.5, 0.5, width - 0.5, height - 0.5, self.radius,
                       fill="", outline=glow, width=S(4), tags="bg")
            round_rect(self, 0.5, 0.5, width - 0.5, height - 0.5, self.radius,
                       fill=FIELD, outline=ACCENT_TEXT, width=2,
                       tags="bg")
        else:
            round_rect(self, 0.5, 0.5, width - 0.5, height - 0.5, self.radius,
                       fill=FIELD, outline=LINE, width=1, tags="bg")
        if self.icon:
            draw_icon(self, self.icon, S(24), height / 2, S(19),
                      ACCENT_TEXT if self._focused else MUTED, tags=("bg",))
        left = S(44) if self.icon else S(16)
        self.coords(self._window, left, height / 2)
        self.itemconfigure(self._window, width=max(width - left - S(14), S(40)))
        self.tag_lower("bg")


class TextArea(Card):
    """Multi-line input inside a rounded card, with an optional live counter."""

    def __init__(self, parent, placeholder: str = "", initial: str = "", height: int = 200,
                 fill: str | None = None, outline: str | None = None, size: float = 15,
                 max_length: int | None = None):
        fill = fill or FIELD
        super().__init__(parent, pad=10, radius=RADIUS_CARD, fill=fill, outline=outline,
                         autosize=False)
        self.configure(height=S(height))
        self.text = tk.Text(self.body, bg=fill, fg=TEXT, insertbackground=ACCENT,
                            relief="flat", bd=0, highlightthickness=0, wrap="word",
                            font=font(size), padx=S(8), pady=S(6), spacing1=S(2),
                            spacing3=S(4), selectbackground=SELECT,
                            selectforeground=SELECT_FG, tabs=())
        self.text.pack(fill="both", expand=True)
        self.text.insert("1.0", initial)
        self._focused = False
        self.text.bind("<FocusIn>", self._on_focus)
        self.text.bind("<FocusOut>", self._on_blur)
        self.max_length = max_length
        if max_length:
            self.text.bind("<<Modified>>", self._clip_to_limit)
        self.redraw()

    def _clip_to_limit(self, _event=None) -> None:
        if not self.text.edit_modified():
            return
        self.text.edit_modified(False)
        if not self.max_length:
            return
        if len(self.text.get("1.0", "end-1c")) > self.max_length:
            self.text.delete(f"1.0 + {self.max_length} chars", "end")

    def _on_focus(self, _event=None) -> None:
        self._focused = True
        self.redraw()

    def _on_blur(self, _event=None) -> None:
        self._focused = False
        self.redraw()

    def get(self) -> str:
        return self.text.get("1.0", "end").strip()

    def set(self, value: str) -> None:
        self.text.delete("1.0", "end")
        self.text.insert("1.0", value)

    def focus(self) -> None:
        self.text.focus_set()

    def redraw(self) -> None:
        if not _alive(self):
            return
        self.delete("outline")
        width = max(self.winfo_width(), S(40))
        height = max(self.winfo_height(), S(40))
        shadow = mix(_parent_bg(self), "#0E1409", 0.07 if not is_dark() else 0.45)
        round_rect(self, S(1), S(2), width - S(1), height, self.radius, fill=shadow,
                   outline="", tags="outline")
        if getattr(self, "_focused", False):
            round_rect(self, 0.5, 0.5, width - S(2) - 0.5, height - S(3) - 0.5, self.radius,
                       fill=self.fill, outline=ACCENT_TEXT, width=2, tags="outline")
        else:
            round_rect(self, 0.5, 0.5, width - S(2) - 0.5, height - S(3) - 0.5, self.radius,
                       fill=self.fill, outline=self.outline, width=1, tags="outline")
        self.tag_lower("outline")
        self.coords(self._window, self.pad + S(1), self.pad)
        self.itemconfigure(self._window, width=max(width - self.pad * 2 - S(2), S(40)),
                           height=max(height - self.pad * 2 - S(4), S(40)))


class NavItem(Surface):
    """Sidebar step row: 40px icon tile, title, subtitle, hover/active/completed/locked."""

    def __init__(self, parent, index: int, title: str, caption: str, height: int = 58,
                 command=None, bg: str | None = None, glyph: str = ""):
        super().__init__(parent, height=height, bg=bg or _parent_bg(parent))
        self.index = index
        self.title = title
        self.caption = caption
        self.glyph = glyph
        self.command = command
        self.state = "upcoming"  # upcoming | locked | reached | active
        self._hover = 0.0
        self._anim_job = None
        self.configure(cursor="hand2", takefocus=1)
        self.bind("<Enter>", lambda _e: self._animate(1.0))
        self.bind("<Leave>", lambda _e: self._animate(0.0))
        self.bind("<Button-1>", lambda _e: self.command and self.command(self.index))
        self.bind("<Return>", lambda _e: self.command and self.command(self.index))
        self.redraw()

    def set_state(self, state: str) -> None:
        if state != self.state:
            self.state = state
            self.redraw()

    def _animate(self, target: float) -> None:
        if self._anim_job:
            try:
                self.after_cancel(self._anim_job)
            except Exception:  # noqa: BLE001
                pass
        start = self._hover
        if not motion_enabled():
            self._hover = target
            self.redraw()
            return

        def step(frame: int = 0) -> None:
            if not _alive(self):
                return
            progress = min(1.0, frame / 4)
            eased = ease_out_cubic(progress)
            self._hover = start + (target - start) * eased
            self.redraw()
            if progress < 1.0:
                self._anim_job = self.after(16, lambda: step(frame + 1))
            else:
                self._anim_job = None

        step()

    def redraw(self) -> None:
        if not _alive(self):
            return
        self.delete("all")
        base = _parent_bg(self)
        width = max(self.winfo_width(), S(140))
        height = max(self.winfo_height(), S(40))
        active = self.state == "active"
        completed = self.state == "reached"
        locked = self.state == "locked"
        fade = 0.5 if locked else 0.0

        def op(color: str) -> str:
            return mix(color, base, fade) if fade else color

        if active:
            fill = mix(base, ACCENT, 0.18)
            outline = mix(base, ACCENT, 0.55)
        elif self._hover > 0.01:
            fill = mix(base, PANEL_HIGH, 0.55 + 0.45 * self._hover)
            outline = ""
        else:
            fill = ""
            outline = ""
        if fill:
            round_rect(self, 0, 0, width, height, S(10), fill=fill,
                       outline=outline or fill, width=1)
        if active:
            round_rect(self, 0, S(10), S(3), height - S(10), S(2), fill=ACCENT, outline="")

        tile = S(40)
        tile_x = S(12) + S(2) * self._hover
        tile_y = height / 2 - tile / 2
        if active:
            tile_fill, tile_line, icon_color = ACCENT_SOFT, mix(ACCENT_SOFT, ACCENT, 0.6), ACCENT_TEXT
        elif completed:
            tile_fill, tile_line, icon_color = PANEL, LINE, TEXT
        else:
            tile_fill, tile_line, icon_color = FIELD, LINE_SOFT, MUTED
        round_rect(self, tile_x, tile_y, tile_x + tile, tile_y + tile, S(10),
                   fill=op(tile_fill), outline=op(tile_line), width=1)
        icon = self.glyph or "chevron-right"
        draw_icon(self, icon, tile_x + tile / 2, tile_y + tile / 2, S(20), op(icon_color))
        if completed:
            cx = tile_x + tile - S(4)
            cy = tile_y + tile - S(4)
            r = S(8)
            self.create_oval(cx - r, cy - r, cx + r, cy + r, fill=ACCENT, outline=base, width=S(2))
            draw_icon(self, "check", cx, cy, S(12), ACCENT_INK)

        text_x = S(12) + tile + S(12)
        title_color = ACCENT_TEXT if active else (TEXT if completed else TEXT_DIM)
        self.create_text(text_x, height / 2 - S(10), text=self.title, anchor="w",
                         fill=op(title_color), font=font(14, "semibold"))
        self.create_text(text_x, height / 2 + S(11), text=self.caption, anchor="w",
                         fill=op(MUTED), font=font(12))


class RingIndicator(tk.Canvas):
    """Readiness ring: hollow when pending, lime-filled with an animated tick when done."""

    def __init__(self, parent, done: bool = False, bg: str | None = None):
        self.bg = bg or _parent_bg(parent)
        size = S(20)
        super().__init__(parent, width=size, height=size, bg=self.bg,
                         highlightthickness=0, bd=0)
        self.size = size
        self.done = bool(done)
        self._progress = 1.0 if done else 0.0
        self._job = None
        self.redraw()

    def set_done(self, done: bool, animate: bool = True) -> None:
        done = bool(done)
        if done == self.done:
            return
        self.done = done
        if not animate or not motion_enabled():
            self._progress = 1.0 if done else 0.0
            self.redraw()
            return
        if self._job:
            try:
                self.after_cancel(self._job)
            except Exception:  # noqa: BLE001
                pass
        frames = 10
        self._progress = 0.0 if done else 1.0

        def step(frame: int = 0) -> None:
            if not _alive(self):
                return
            t = min(1.0, frame / frames)
            self._progress = t if done else 1 - t
            self.redraw()
            if t < 1.0:
                self._job = self.after(30, lambda: step(frame + 1))
            else:
                self._job = None

        step()

    def redraw(self) -> None:
        if not _alive(self):
            return
        self.delete("all")
        size = self.size
        c = size / 2
        r = size / 2 - S(2)
        if not self.done and self._progress <= 0.01:
            self.create_oval(c - r, c - r, c + r, c + r, outline=MUTED, width=max(1, S(1.8)))
            return
        if self.done and self._progress >= 0.99:
            self.create_oval(c - r, c - r, c + r, c + r, fill=ACCENT, outline=ACCENT)
        elif self.done:
            # ring fills as the tick draws
            self.create_oval(c - r, c - r, c + r, c + r, outline=MUTED, width=max(1, S(1.8)))
            ext = -359 * max(0.05, self._progress)
            self.create_arc(c - r, c - r, c + r, c + r, start=90, extent=ext, style="arc",
                            outline=ACCENT, width=max(2, S(2.4)))
        else:
            self.create_oval(c - r, c - r, c + r, c + r, outline=MUTED, width=max(1, S(1.8)))
            return
        # Tick path in 20px design space, revealed by stroke progress.
        a = (5.2, 10.2)
        b = (8.8, 13.8)
        d = (15.6, 6.2)
        p = max(0.0, min(1.0, self._progress))
        scale = size / 20.0
        pa = (a[0] * scale, a[1] * scale)
        pb = (b[0] * scale, b[1] * scale)
        pd = (d[0] * scale, d[1] * scale)
        seg1 = ((pb[0] - pa[0]) ** 2 + (pb[1] - pa[1]) ** 2) ** 0.5
        seg2 = ((pd[0] - pb[0]) ** 2 + (pd[1] - pb[1]) ** 2) ** 0.5
        total = seg1 + seg2
        shown = total * p
        if shown <= seg1:
            t = shown / seg1 if seg1 else 0
            end = (pa[0] + (pb[0] - pa[0]) * t, pa[1] + (pb[1] - pa[1]) * t)
            points = [pa, end]
        else:
            t = (shown - seg1) / seg2 if seg2 else 0
            end = (pb[0] + (pd[0] - pb[0]) * t, pb[1] + (pd[1] - pb[1]) * t)
            points = [pa, pb, end]
        if p > 0.02:
            self.create_line(*[v for point in points for v in point], fill=ACCENT_INK,
                             width=max(2, S(1.8)), capstyle="round", joinstyle="round")


class Pill(Surface):
    """Status chip with a 6px dot; ``pulse`` animates the dot."""

    def __init__(self, parent, text: str = "", color: str | None = None, height: int = 28,
                 size: float = 12, bg: str | None = None, pulsing: bool = False):
        super().__init__(parent, height=height, bg=bg or _parent_bg(parent))
        self.text = text
        self.color = color or MUTED
        self.size = size
        self.font = font(size, "semibold")
        self._pulse = 0.0
        self._pulse_dir = 1
        self._pulse_job = None
        self.pulsing = False
        self.configure(width=self.font.measure(text) + S(36))
        if pulsing:
            self.set(pulsing=True)
        self.redraw()

    def set(self, text: str | None = None, color: str | None = None,
            pulsing: bool | None = None) -> None:
        if text is not None:
            self.text = text
            self.configure(width=self.font.measure(text) + S(36))
        if color is not None:
            self.color = color
        if pulsing is not None:
            self.pulsing = pulsing
            if pulsing and not self._pulse_job:
                if motion_enabled():
                    self._start_pulse()
            elif not pulsing and self._pulse_job:
                try:
                    self.after_cancel(self._pulse_job)
                except Exception:  # noqa: BLE001
                    pass
                self._pulse_job = None
                self._pulse = 0.0
        self.redraw()

    def _start_pulse(self) -> None:
        def tick() -> None:
            if not _alive(self) or not self.pulsing:
                self._pulse_job = None
                return
            self._pulse += 0.14 * self._pulse_dir
            if self._pulse >= 1.0:
                self._pulse, self._pulse_dir = 1.0, -1
            elif self._pulse <= 0.0:
                self._pulse, self._pulse_dir = 0.0, 1
            self.redraw()
            try:
                self._pulse_job = self.winfo_toplevel().after(60, tick)
            except tk.TclError:
                self._pulse_job = None

        tick()

    def redraw(self) -> None:
        if not _alive(self):
            return
        self.delete("all")
        width = max(self.winfo_width(), S(50))
        height = max(self.winfo_height(), S(22))
        if self.color == ACCENT:
            fill = mix(PANEL, ACCENT, 0.16)
            outline = mix(PANEL, ACCENT, 0.55)
            dot = ACCENT
            text_color = ACCENT_TEXT
        else:
            fill = mix(PANEL, self.color, 0.12)
            outline = mix(PANEL, self.color, 0.30)
            dot = mix(self.color, "#FFFFFF", 0.45 * self._pulse)
            text_color = mix(self.color, TEXT, 0.35)
        round_rect(self, 0.5, 0.5, width - 0.5, height - 0.5, height / 2,
                   fill=fill, outline=outline, width=1)
        cy = height / 2
        self.create_oval(S(10), cy - S(3), S(16), cy + S(3), fill=dot, outline="")
        self.create_text(S(22), cy, text=self.text, anchor="w",
                         fill=text_color, font=self.font)


class Progress(Surface):
    """Segmented stepper (or continuous bar when ``steps=0``).

    Completed segments are solid lime; the current segment fills 0 -> 100%
    over ~400 ms with eased motion.
    """

    def __init__(self, parent, height: int = 6, color: str | None = None,
                 track: str | None = None, bg: str | None = None, steps: int = 0):
        self.height_px = S(height)
        super().__init__(parent, height=height, bg=bg or _parent_bg(parent))
        self.color = color or ACCENT
        self.track = track or LINE
        self.steps = steps
        self.value = 0.0
        self._target = 0.0
        self._job = None
        self._started = 0.0
        self.configure(height=self.height_px)
        self.redraw()

    def set(self, fraction: float, animate: bool = True) -> None:
        self._target = max(0.0, min(1.0, fraction))
        if self._job:
            try:
                self.after_cancel(self._job)
            except Exception:  # noqa: BLE001
                pass
            self._job = None
        if not animate or not motion_enabled():
            self.value = self._target
            self.redraw()
            return
        start = self.value
        duration = 400

        def step() -> None:
            if not _alive(self):
                return
            t = min(1.0, (time.monotonic() - self._started) * 1000.0 / duration)
            eased = ease_out_cubic(t)
            self.value = start + (self._target - start) * eased
            self.redraw()
            if t < 1.0:
                self._job = self.after(16, step)
            else:
                self.value = self._target
                self.redraw()
                self._job = None

        self._started = time.monotonic()
        step()

    def redraw(self) -> None:
        if not _alive(self):
            return
        self.delete("all")
        width = max(self.winfo_width(), S(40))
        height = self.height_px
        value = max(0.0, min(1.0, self.value))
        if self.steps <= 0:
            round_rect(self, 0, 0, width, height, height / 2, fill=self.track, outline="")
            filled = value * width
            if filled > 2:
                round_rect(self, 0, 0, filled, height, height / 2, fill=self.color, outline="")
            return
        n = self.steps
        gap = S(6)
        seg_w = (width - gap * (n - 1)) / n
        filled = value * n
        for index in range(n):
            x1 = index * (seg_w + gap)
            x2 = x1 + seg_w
            round_rect(self, x1, 0, x2, height, height / 2, fill=self.track, outline="")
            amount = max(0.0, min(1.0, filled - index))
            if amount > 0.01:
                round_rect(self, x1, 0, x1 + seg_w * amount, height, height / 2,
                           fill=self.color, outline="")


class Meter(Surface):
    """Level meter used for the live speaker capture."""

    BARS = 34

    def __init__(self, parent, height: int = 34, bars: int | None = None,
                 bg: str | None = None, color: str | None = None):
        super().__init__(parent, height=height, bg=bg or _parent_bg(parent))
        self.bars = bars or self.BARS
        self.color = color or ACCENT
        self.level = 0.0
        self.target = 0.0
        self.active = False
        self._job = None
        self.height_px = S(height)
        self.configure(height=self.height_px)
        self._start()

    def set_level(self, level: float, active: bool | None = None) -> None:
        self.target = max(0.0, min(1.0, level))
        if active is not None:
            self.active = active

    def _start(self) -> None:
        def tick() -> None:
            if not _alive(self):
                self._job = None
                return
            target = self.target if self.active else 0.0
            rate = 0.45 if target > self.level else 0.12
            self.level += (target - self.level) * rate
            self.redraw()
            try:
                self._job = self.winfo_toplevel().after(40, tick)
            except tk.TclError:
                self._job = None

        tick()

    def redraw(self) -> None:
        if not _alive(self):
            return
        self.delete("all")
        width = max(self.winfo_width(), S(60))
        height = max(self.winfo_height(), S(16))
        gap = S(3)
        bar_w = max(S(2), (width - gap * (self.bars - 1)) / self.bars)
        lit = int(round(self.level * self.bars))
        for index in range(self.bars):
            x1 = index * (bar_w + gap)
            envelope = 0.35 + 0.65 * (1 - abs(index - (self.bars - 1) / 2) / ((self.bars - 1) / 2))
            height_ratio = max(0.12, min(1.0, envelope * self.level)) if index < lit else 0.12
            bar_h = height * height_ratio
            if index < lit:
                color = mix(self.color, WARN, max(0.0, (index - self.bars * 0.72) / (self.bars * 0.28)))
                if index > self.bars * 0.88:
                    color = DANGER
            else:
                rest = LINE_SOFT if is_dark() else LINE
                color = rest if not self.active else mix(rest, self.color, 0.22)
            round_rect(self, x1, height / 2 - bar_h / 2, x1 + bar_w, height / 2 + bar_h / 2,
                       bar_w / 2, fill=color, outline="")


class DropZone(Surface):
    """Resume drop zone: dashed 120px card, hover lift, drag-over tint, inline
    error shake, and a file row with Replace / remove actions."""

    def __init__(self, parent, on_browse=None, on_remove=None, height: int = 120,
                 bg: str | None = None):
        super().__init__(parent, height=height, bg=bg or _parent_bg(parent))
        self.on_browse = on_browse
        self.on_remove = on_remove
        self.height_px = S(height)
        self.configure(height=self.height_px)
        self.path = ""
        self.error = ""
        self._hover = 0.0
        self._hover_target = 0.0
        self._dragover = False
        self._shake_x = 0.0
        self._shake_job = None
        self._success = 0.0
        self._success_job = None
        self._anim_job = None
        self._replace_box = None
        self._remove_box = None
        self._replace_hover = False
        self._remove_hover = False
        self.title_font = font(15, "semibold")
        self.meta_font = font(12, mono=True)
        self.small_font = font(12, "medium")
        self.configure(cursor="hand2", takefocus=1)
        self.bind("<Button-1>", self._on_click)
        self.bind("<Motion>", self._on_motion)
        self.bind("<Leave>", self._on_leave)
        self.bind("<Enter>", lambda _e: self._set_hover(True))
        self.bind("<Return>", lambda _e: self.on_browse and self.on_browse())
        self.bind("<space>", lambda _e: self.on_browse and self.on_browse())
        self.redraw()

    # ---------------------------------------------------------------- api
    def set_file(self, path: str, animate: bool = True) -> None:
        self.path = path
        self.error = ""
        self._success = 0.0
        if self._success_job:
            try:
                self.after_cancel(self._success_job)
            except Exception:  # noqa: BLE001
                pass
            self._success_job = None
        self.redraw()
        if animate and motion_enabled() and path:
            def step(frame: int = 0) -> None:
                if not _alive(self):
                    return
                self._success = min(1.0, frame / 9.0)
                self.redraw()
                if self._success < 1.0:
                    self._success_job = self.after(30, lambda: step(frame + 1))
                else:
                    self._success_job = None

            step()

    def set_empty(self) -> None:
        self.path = ""
        self.error = ""
        self._success = 0.0
        self.redraw()

    def set_drag_over(self, active: bool) -> None:
        if self._dragover != active:
            self._dragover = active
            self.redraw()

    def show_error(self, message: str) -> None:
        self.error = message
        self.path = ""
        self.redraw()
        if self._shake_job:
            try:
                self.after_cancel(self._shake_job)
            except Exception:  # noqa: BLE001
                pass
            self._shake_job = None
        if not motion_enabled():
            return
        started = time.monotonic()
        duration = 0.42  # 3 cycles of ~140ms, inside the 400ms budget
        cycles = 3

        def step() -> None:
            if not _alive(self):
                return
            t = min(1.0, (time.monotonic() - started) / duration)
            self._shake_x = math.sin(t * cycles * 2 * math.pi) * S(6) * (1 - t * 0.5)
            self.redraw()
            if t < 1.0:
                self._shake_job = self.after(16, step)
            else:
                self._shake_x = 0.0
                self._shake_job = None
                self.redraw()

        step()

    def _set_hover(self, active: bool) -> None:
        self._hover_target = 1.0 if active else 0.0
        if not motion_enabled():
            self._hover = self._hover_target
            self.redraw()
            return
        if self._anim_job:
            try:
                self.after_cancel(self._anim_job)
            except Exception:  # noqa: BLE001
                pass
            self._anim_job = None
        start = self._hover

        def step(frame: int = 0) -> None:
            if not _alive(self):
                return
            t = min(1.0, frame / 5.0)
            self._hover = start + (self._hover_target - start) * ease_out_cubic(t)
            self.redraw()
            if t < 1.0:
                self._anim_job = self.after(14, lambda: step(frame + 1))
            else:
                self._anim_job = None

        step()

    # -------------------------------------------------------------- events
    def _on_leave(self, _event=None) -> None:
        self._replace_hover = self._remove_hover = False
        self._set_hover(False)

    def _on_motion(self, event) -> None:
        inside_r = self._box_hit(self._replace_box, event.x, event.y)
        inside_x = self._box_hit(self._remove_box, event.x, event.y)
        if inside_r != self._replace_hover or inside_x != self._remove_hover:
            self._replace_hover, self._remove_hover = inside_r, inside_x
            self.redraw()

    @staticmethod
    def _box_hit(box, x, y) -> bool:
        return bool(box and box[0] <= x <= box[2] and box[1] <= y <= box[3])

    def _on_click(self, event) -> None:
        if self.path:
            if self._box_hit(self._remove_box, event.x, event.y):
                if self.on_remove:
                    self.on_remove()
                return
            if self._box_hit(self._replace_box, event.x, event.y):
                if self.on_browse:
                    self.on_browse()
                return
            if self.on_browse:
                self.on_browse()
            return
        if self.on_browse:
            self.on_browse()

    # ------------------------------------------------------------ drawing
    def _dashed_border(self, x1, y1, x2, y2, radius, color, width, tags):
        self.create_line(x1 + radius, y1, x2 - radius, y1, fill=color, width=width,
                         dash=(S(6), S(4)), tags=tags)
        self.create_line(x1 + radius, y2, x2 - radius, y2, fill=color, width=width,
                         dash=(S(6), S(4)), tags=tags)
        self.create_line(x1, y1 + radius, x1, y2 - radius, fill=color, width=width,
                         dash=(S(6), S(4)), tags=tags)
        self.create_line(x2, y1 + radius, x2, y2 - radius, fill=color, width=width,
                         dash=(S(6), S(4)), tags=tags)
        d = radius * 2
        for ax1, ay1, ax2, ay2, start in (
            (x1, y1, x1 + d, y1 + d, 90), (x2 - d, y1, x2, y1 + d, 0),
            (x2 - d, y2 - d, x2, y2, 270), (x1, y2 - d, x1 + d, y2, 180),
        ):
            self.create_arc(ax1, ay1, ax2, ay2, start=start, extent=90, style="arc",
                            outline=color, width=width, tags=tags)

    @staticmethod
    def _size_text(path: str) -> str:
        try:
            size = os.path.getsize(path)
        except OSError:
            return ""
        if size >= 1048576:
            return f"{size / 1048576:.1f} MB"
        if size >= 1024:
            return f"{size / 1024:.0f} KB"
        return f"{size} B"

    def redraw(self) -> None:
        if not _alive(self):
            return
        self.delete("all")
        width = max(self.winfo_width(), S(200))
        height = max(self.winfo_height(), self.height_px)
        base = _parent_bg(self)
        dx = self._shake_x
        hover = self._hover
        drag = self._dragover
        border = ACCENT if (hover > 0.05 or drag) else LINE
        if self.error:
            border = DANGER
        if drag:
            border = ACCENT
        x1, y1 = S(3) + dx, S(3)
        x2, y2 = width - S(3) + dx, height - S(2)
        if drag:
            x1 -= S(1)
            y1 -= S(1)
            x2 += S(1)
            y2 += S(1)
        fill = mix(base, ACCENT, 0.08) if drag else PANEL
        if hover > 0.02 and not drag:
            glow = mix(base, ACCENT, 0.35 * hover)
            round_rect(self, x1 - S(2), y1 - S(2), x2 + S(2), y2 + S(2), S(14),
                       fill="", outline=glow, width=S(2))
        round_rect(self, x1, y1, x2, y2, S(12), fill=fill, outline="")
        self._dashed_border(x1, y1, x2, y2, S(12), border, max(1, S(1.5)), ("border",))

        cx = (x1 + x2) / 2
        error_space = S(22) if self.error else 0
        if self.path:
            self._draw_file(x1, x2, y1, y2, base)
        else:
            self._draw_empty(cx, y1, y2, hover, error_space)
        if self.error:
            self.create_text(x1 + S(16), y2 - S(14) + S(1), text=self.error, anchor="w",
                             fill=DANGER, font=self.small_font)

    def _draw_empty(self, cx, y1, y2, hover, error_space):
        tile = S(48)
        float_y = -S(2) * hover
        top = y1 + S(16) + float_y
        tile_fill = mix(ACCENT_SOFT, ACCENT, 0.10 * hover)
        round_rect(self, cx - tile / 2, top, cx + tile / 2, top + tile, S(12),
                   fill=tile_fill, outline=mix(ACCENT_SOFT, ACCENT, 0.5), width=1)
        icon_color = ACCENT_TEXT
        draw_icon(self, "upload-cloud", cx, top + tile / 2, S(24), icon_color)
        self.create_text(cx, top + tile + S(14), text="Choose a resume PDF",
                         fill=TEXT, font=self.title_font)
        self.create_text(cx, top + tile + S(34), text="PDF · up to 12 MB",
                         fill=muted_placeholder(), font=self.meta_font)

    def _draw_file(self, x1, x2, y1, y2, base):
        cy = (y1 + y2) / 2 - (S(8) if self.error else 0)
        tx = x1 + S(18)
        tile = S(48)
        round_rect(self, tx, cy - tile / 2, tx + tile, cy + tile / 2, S(12),
                   fill=ACCENT_SOFT, outline=mix(ACCENT_SOFT, ACCENT, 0.5), width=1)
        draw_icon(self, "file-text", tx + tile / 2, cy, S(24), ACCENT_TEXT)

        name_x = tx + tile + S(14)
        right_limit = x2 - S(196)
        name = fit_text(self.title_font, os.path.basename(self.path), max(S(80), right_limit - name_x))
        self.create_text(name_x, cy - S(11), text=name, anchor="w", fill=TEXT,
                         font=self.title_font)
        meta = " · ".join(part for part in (self._size_text(self.path), "PDF") if part)
        self.create_text(name_x, cy + S(11), text=meta, anchor="w", fill=MUTED,
                         font=self.meta_font)

        # Success tick draws in (stroke reveal) beside the meta.
        if self._success > 0.01:
            r = S(9)
            cx = x2 - S(24)
            cyy = y1 + S(20)
            self.create_oval(cx - r, cyy - r, cx + r, cyy + r, fill=ACCENT, outline="")
            p = self._success
            a = (cx - S(4), cyy)
            b = (cx - S(1), cyy + S(3))
            d = (cx + S(4), cyy - S(3))
            if p < 0.5:
                t = p / 0.5
                end = (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
                self.create_line(*a, *end, fill=ACCENT_INK, width=max(2, S(1.8)), capstyle="round")
            else:
                t = (p - 0.5) / 0.5
                end = (b[0] + (d[0] - b[0]) * t, b[1] + (d[1] - b[1]) * t)
                self.create_line(*a, *b, *end, fill=ACCENT_INK, width=max(2, S(1.8)),
                                 capstyle="round", joinstyle="round")

        # Replace pill
        bw, bh = S(82), S(34)
        rx2 = x2 - S(16)
        rx1 = rx2 - bw
        ry1 = cy - bh / 2
        ry2 = cy + bh / 2
        self._replace_box = (rx1, ry1, rx2, ry2)
        rfill = PANEL_HIGH if self._replace_hover else PANEL
        round_rect(self, rx1, ry1, rx2, ry2, S(10), fill=rfill, outline=LINE, width=1)
        self.create_text((rx1 + rx2) / 2, cy, text="Replace", fill=TEXT, font=self.small_font)

        # Remove icon button
        xw = S(34)
        xx2 = rx1 - S(8)
        xx1 = xx2 - xw
        self._remove_box = (xx1, ry1, xx2, ry2)
        xfill = PANEL_HIGH if self._remove_hover else base
        round_rect(self, xx1, ry1, xx2, ry2, S(10), fill=xfill, outline="")
        draw_icon(self, "x", (xx1 + xx2) / 2, cy, S(17),
                  DANGER if self._remove_hover else TEXT_DIM)


def muted_placeholder() -> str:
    """Muted text at 70% strength, used for hints and placeholders."""
    return mix(MUTED, FIELD, 0.30)


class SkeletonList(Surface):
    """Shimmering placeholder rows for the Interview history list."""

    ROW_H = 66

    def __init__(self, parent, rows: int = 4, bg: str | None = None):
        self.rows = max(1, rows)
        super().__init__(parent, height=self.rows * self.ROW_H + 8, bg=bg or _parent_bg(parent))
        self.phase = 0.0
        self._job = None
        self._tick()

    def _tick(self) -> None:
        def loop() -> None:
            if not _alive(self):
                self._job = None
                return
            if motion_enabled():
                self.phase = (self.phase + 0.05) % 1.0
                self.redraw()
            try:
                self._job = self.winfo_toplevel().after(50, loop)
            except tk.TclError:
                self._job = None

        loop()

    def redraw(self) -> None:
        if not _alive(self):
            return
        self.delete("all")
        width = max(self.winfo_width(), S(200))
        row_h = S(self.ROW_H)
        for index in range(self.rows):
            top = index * row_h
            round_rect(self, S(2), top + S(2), width - S(4), top + row_h - S(6), S(12),
                       fill=PANEL, outline=LINE, width=1)
            wave = 0.5 + 0.5 * math.sin((self.phase + index * 0.13) * 2 * math.pi)
            bar = mix(PANEL_HIGH, PANEL_HOVER, wave * 0.6)
            round_rect(self, S(16), top + S(16), S(60), top + S(42), S(8),
                       fill=bar, outline="")
            round_rect(self, S(74), top + S(15), S(74) + int((width - S(120)) * 0.42),
                       top + S(29), S(6), fill=bar, outline="")
            round_rect(self, S(74), top + S(35), S(74) + int((width - S(120)) * 0.28),
                       top + S(45), S(5), fill=mix(bar, PANEL, 0.35), outline="")


def show_toast(host: tk.Misc, message: str, kind: str = "info", duration: int = 2400) -> None:
    """Float a rounded notice just above the bottom edge, then fade it out."""
    palette = {"info": INFO, "success": SUCCESS, "warn": WARN, "error": DANGER}
    color = palette.get(kind, INFO)
    text_font = font(13, "semibold")
    max_width = S(520)
    usable = max_width - S(56)
    lines: list[str] = []
    current = ""
    for word in message.split():
        candidate = f"{current} {word}".strip()
        if current and text_font.measure(candidate) > usable:
            lines.append(current)
            current = word
        else:
            current = candidate
    if current:
        lines.append(current)
    lines = lines or [""]
    if len(lines) > 3:
        lines = lines[:3]
        while len(lines[-1]) > 4 and text_font.measure(lines[-1] + "…") > usable:
            lines[-1] = lines[-1][:-2].rstrip()
        lines[-1] += "…"
    width = min(max_width, max(text_font.measure(line) for line in lines) + S(56))
    height = text_font.metrics("linespace") * len(lines) + S(20)
    canvas = tk.Canvas(host, width=width, height=height, bg=_parent_bg(host),
                       highlightthickness=0, bd=0)
    rest_y = -S(18)
    start_y = S(40)
    canvas.place(relx=0.5, rely=1.0, anchor="s", y=start_y if motion_enabled() else rest_y)
    try:
        canvas.tk.call("raise", str(canvas))
    except tk.TclError:
        pass
    fill = PANEL
    round_rect(canvas, S(1), S(2), width - S(1), height, S(12),
               fill=mix(_parent_bg(host), "#0E1409", 0.10 if not is_dark() else 0.5),
               outline="")
    round_rect(canvas, 0.5, 0.5, width - S(2) - 0.5, height - S(3) - 0.5, S(12),
               fill=fill, outline=mix(fill, color, 0.40), width=1)
    canvas.create_oval(S(14), height / 2 - S(3), S(20), height / 2 + S(3), fill=color,
                       outline="")
    canvas.create_text(S(28), height / 2 - S(1), text="\n".join(lines), anchor="w",
                       justify="left", fill=TEXT, font=text_font)
    if motion_enabled():
        def slide(step: int = 0) -> None:
            if not canvas.winfo_exists():
                return
            progress = min(1.0, step / 7)
            eased = ease_out_cubic(progress)
            canvas.place_configure(y=int(start_y + (rest_y - start_y) * eased))
            if progress < 1.0:
                canvas.after(16, lambda: slide(step + 1))

        slide()
    canvas.after(duration, lambda: canvas.destroy() if canvas.winfo_exists() else None)


def divider(parent, color: str = LINE_SOFT, pad: int = 0) -> tk.Frame:
    line = tk.Frame(parent, bg=color, height=1)
    line.pack(fill="x", pady=S(pad))
    return line


class Spinner(tk.Canvas):
    """Thin circular arc that turns at a constant speed (loading overlay)."""

    SEGMENTS = 44

    def __init__(self, parent, size: int = 48, thickness: int = 3, sweep: float = 282.0,
                 degrees: float = 5.2, interval: int = 16, bg: str | None = None):
        self.bg = bg or _parent_bg(parent)
        super().__init__(parent, width=S(size), height=S(size), bg=self.bg,
                         highlightthickness=0, bd=0)
        self.size_px = S(size)
        self.thickness = max(2, S(thickness))
        self.span = sweep / self.SEGMENTS
        self.degrees = degrees
        self.interval = interval
        self.angle = 0.0
        self._job = None
        radius = self.size_px / 2 - self.thickness
        self._offsets: list[float] = []
        self._items: list[int] = []
        for index in range(self.SEGMENTS):
            t = index / (self.SEGMENTS - 1)
            fade = 0.15 + 0.85 * min(1.0, t / 0.3)
            color = mix(mix(self.bg, ACCENT, 0.25 * fade), ACCENT, t ** 0.8)
            self._items.append(self.create_line(0, 0, 0, 0, width=self.thickness,
                                                fill=color, capstyle="round"))
            self._offsets.append(t * sweep)
        self._radius = radius
        self._draw()

    def _draw(self) -> None:
        centre = self.size_px / 2
        for item, offset in zip(self._items, self._offsets):
            start = math.radians(self.angle + offset)
            end = math.radians(self.angle + offset + self.span)
            self.coords(
                item,
                centre + self._radius * math.cos(start), centre + self._radius * math.sin(start),
                centre + self._radius * math.cos(end), centre + self._radius * math.sin(end),
            )

    def start(self) -> None:
        if self._job:
            return
        if not motion_enabled():
            return

        def tick() -> None:
            if not _alive(self):
                self._job = None
                return
            self.angle = (self.angle + self.degrees) % 360.0
            self._draw()
            try:
                self._job = self.winfo_toplevel().after(self.interval, tick)
            except tk.TclError:
                self._job = None

        tick()

    def stop(self) -> None:
        if not self._job:
            return
        try:
            self.after_cancel(self._job)
        except tk.TclError:
            pass
        self._job = None


class LoadingOverlay(tk.Frame):
    """Full-window loading state: centred spinner, one muted line of copy."""

    def __init__(self, master, text: str = "Loading dashboard..."):
        super().__init__(master, bg=BG)
        self.place(relx=0, rely=0, relwidth=1, relheight=1)
        try:
            self.tk.call("raise", str(self))
        except tk.TclError:
            pass
        centre = tk.Frame(self, bg=BG)
        centre.place(relx=0.5, rely=0.5, anchor="center")
        self.spinner = Spinner(centre, size=48, thickness=3, bg=BG)
        self.spinner.pack()
        self.caption = tk.Label(centre, text=text, bg=BG, fg=MUTED, font=font(13))
        self.caption.pack(pady=(S(18), 0))
        self.spinner.start()

    def set_text(self, text: str) -> None:
        if self.caption.winfo_exists():
            self.caption.configure(text=text)

    def close(self) -> None:
        self.spinner.stop()
        if self.winfo_exists():
            self.destroy()
