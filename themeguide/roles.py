"""VS Code colour theme -> theme-guide roles. The rules are specified in docs/roles.md.

The JSONC reader and colour helpers are ported from orca-config-cloud
(github.com/dvystrcil/orca-config-cloud, orca_config_cloud/themes.py, MIT, same author),
which ported them from fc-viewer's web/lib/theme.js.

Every role value this module returns is a #rrggbb string it wrote itself, so a
target may put it into CSS as is. A theme value that is not a hex colour is ignored.
"""
from __future__ import annotations

import json
import re

ROLES = ("bg", "fg", "muted", "line", "surface2", "chrome", "accent", "on_accent", "link",
         "hover", "control", "info", "success", "warning", "error")

# Status colours differ per palette: each must reach 3:1 on its bg and stay apart from the other
# three for colour-blind users (docs/roles.md, "Status colours"; tests/test_roles.py checks both).
BUILTIN = {
    "dark": {"bg": "#161614", "fg": "#ecebe6", "muted": "#9c9a92", "line": "#33322e",
             "accent": "#4fc39a",
             "info": "#3c89e5", "success": "#00c894", "warning": "#ff950b", "error": "#f44933"},
    "light": {"bg": "#fbfaf7", "fg": "#1d1d1b", "muted": "#6b6a65", "line": "#e4e1d8",
              "accent": "#0b6e4f",
              "info": "#1989e9", "success": "#186a02", "warning": "#c27400", "error": "#ce0b45"},
}

MIN_CONTRAST = 3.0  # accent and link against bg (WCAG non-text contrast)

_HEX = re.compile(r"#([0-9a-fA-F]{3,4}|[0-9a-fA-F]{6}|[0-9a-fA-F]{8})")
_NAME_OK = re.compile(r"[^A-Za-z0-9 _.,()+&'-]")


# ---- JSONC ------------------------------------------------------------------------------
def _string_end(s: str, i: int) -> int:
    j = i + 1
    while j < len(s) and s[j] != '"':
        j += 2 if s[j] == "\\" else 1
    return j + 1


def strip_jsonc(src: str) -> str:
    """drop // and /* */ comments and trailing commas outside strings"""
    out, i, n = [], 0, len(src)
    while i < n:
        if src[i] == '"':
            j = _string_end(src, i)
            out.append(src[i:j])
            i = j
        elif src.startswith("//", i):
            while i < n and src[i] != "\n":
                i += 1
        elif src.startswith("/*", i):
            e = src.find("*/", i + 2)
            i = n if e < 0 else e + 2
        else:
            out.append(src[i])
            i += 1
    s, res, k = "".join(out), [], 0
    while k < len(s):
        c = s[k]
        if c == '"':
            j = _string_end(s, k)
            res.append(s[k:j])
            k = j
            continue
        if c == ",":
            j = k + 1
            while j < len(s) and s[j].isspace():
                j += 1
            if j < len(s) and s[j] in "}]":
                k += 1
                continue
        res.append(c)
        k += 1
    return "".join(res)


def load_theme(src: str) -> dict:
    t = json.loads(strip_jsonc(src))
    if not isinstance(t, dict):
        raise ValueError("a VS Code theme is a JSON object")
    return t


# ---- colours ----------------------------------------------------------------------------
def parse_color(s):
    """(r, g, b, alpha 0..1) from #rgb, #rgba, #rrggbb or #rrggbbaa; None for anything else"""
    if not isinstance(s, str):
        return None
    m = _HEX.fullmatch(s.strip(" "))
    if not m:
        return None
    h = m.group(1)
    if len(h) <= 4:
        h = "".join(c + c for c in h)
    r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
    return r, g, b, (int(h[6:8], 16) / 255 if len(h) == 8 else 1.0)


def _hex(r, g, b) -> str:
    return "#" + "".join(f"{int(max(0, min(255, x)) + 0.5):02x}" for x in (r, g, b))


def over(fg, bg):
    """a (possibly translucent) colour flattened over an opaque background, as #rrggbb"""
    f, b = parse_color(fg), parse_color(bg)
    if not f:
        return None
    if not b or f[3] >= 1:
        return _hex(*f[:3])
    a = f[3]
    return _hex(*(f[i] * a + b[i] * (1 - a) for i in range(3)))


def mix(a, b, t):
    """t = 0 -> a, t = 1 -> b"""
    x, y = parse_color(a), parse_color(b)
    return _hex(*(x[i] + (y[i] - x[i]) * t for i in range(3)))


def contrast(a, b) -> float:
    """WCAG contrast ratio of two opaque colours, 1..21"""
    def lum(c):
        lin = [(v / 255) / 12.92 if v / 255 <= 0.04045 else ((v / 255 + 0.055) / 1.055) ** 2.4 for v in c[:3]]
        return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]
    la, lb = sorted((lum(parse_color(a)), lum(parse_color(b))), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def best_text_on(color) -> str:
    return max(("#000000", "#ffffff"), key=lambda t: contrast(t, color))


# ---- mapping ----------------------------------------------------------------------------
def theme_type(t: dict) -> str:
    ty = str(t.get("type") or "").lower()
    if ty in ("light", "hc-light"):
        return "light"
    if ty in ("dark", "hc-black", "hc"):
        return "dark"
    colors = t.get("colors") if isinstance(t.get("colors"), dict) else {}
    bg = parse_color(colors.get("editor.background"))
    if bg and (0.2126 * bg[0] + 0.7152 * bg[1] + 0.0722 * bg[2]) / 255 > 0.5:
        return "light"
    return "dark"


def safe_name(t: dict) -> str:
    return _NAME_OK.sub("", str(t.get("name") or "Imported theme"))[:100].strip() or "Imported theme"


def vscode_to_roles(t: dict) -> dict:
    """VS Code theme object -> {name, type, roles}; the rules are docs/roles.md"""
    ty = theme_type(t)
    base = BUILTIN[ty]
    c = t.get("colors") if isinstance(t.get("colors"), dict) else {}

    bg = over(c.get("editor.background"), base["bg"]) or base["bg"]

    def on(*keys):
        for k in keys:
            v = over(c.get(k), bg)
            if v:
                return v
        return None

    def readable(*keys):  # the first candidate that stands out from bg
        for k in keys:
            v = on(k)
            if v and contrast(v, bg) >= MIN_CONTRAST:
                return k, v
        return None, None

    fg_given = on("editor.foreground", "foreground")
    fg = fg_given or base["fg"]
    surface2 = on("editorGroupHeader.tabsBackground", "sideBar.background", "activityBar.background") \
        or mix(bg, fg, 0.05)
    accent_key, accent = readable("button.background", "focusBorder", "textLink.foreground")
    accent = accent or base["accent"]
    on_accent = (on("button.foreground") if accent_key == "button.background" else None) \
        or best_text_on(accent)

    r = {
        "bg": bg,
        "fg": fg,
        "muted": on("descriptionForeground") or (mix(fg, bg, 0.3) if fg_given else base["muted"]),
        "line": on("panel.border", "editorGroup.border") or (mix(fg, bg, 0.8) if fg_given else base["line"]),
        "surface2": surface2,
        "chrome": on("titleBar.activeBackground", "activityBar.background") or surface2,
        "accent": accent,
        "on_accent": on_accent,
        "link": readable("textLink.foreground")[1] or accent,
        "hover": on("list.hoverBackground") or mix(bg, accent, 0.2),
        "control": on("button.secondaryBackground") or mix(bg, fg, 0.15),
        "info": on("terminal.ansiBlue") or base["info"],
        "success": on("terminal.ansiGreen") or base["success"],
        "warning": on("terminal.ansiYellow") or base["warning"],
        "error": on("errorForeground", "terminal.ansiRed") or base["error"],
    }
    assert tuple(r) == ROLES
    return {"name": safe_name(t), "type": ty, "roles": r}
