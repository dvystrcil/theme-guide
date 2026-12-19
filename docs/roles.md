# Roles

A role is one job a colour does in a UI. `themeguide/roles.py` picks each role
from a VS Code theme by the rules below. A target never reads a VS Code key
directly; it reads roles.

## Reading the theme

- The file may be JSONC (comments and trailing commas are allowed).
- **Type** is `dark` or `light`: from `type` (`hc-black` → dark, `hc-light` →
  light), else from how bright `editor.background` is, else dark.
- A colour is accepted only as `#rgb`, `#rgba`, `#rrggbb` or `#rrggbbaa`.
  Anything else is ignored, as if the key were missing.
- A see-through colour (`#rrggbbaa`) is flattened over `bg`, so every role is
  an opaque `#rrggbb`.

## The rules

"→" means "else". The first key that is present wins. `mix(a, b, t)` goes from
`a` (t = 0) to `b` (t = 1). **Builtin** is the built-in dark or light palette
in `roles.py`, chosen by type.

| Role | Job | Rule |
|---|---|---|
| `bg` | page and card background | `editor.background` → builtin |
| `fg` | body text | `editor.foreground` → `foreground` → builtin |
| `muted` | secondary text | `descriptionForeground` → mix(fg, bg, 0.3) if the theme set fg → builtin |
| `line` | borders, dividers | `panel.border` → `editorGroup.border` → mix(fg, bg, 0.8) if the theme set fg → builtin |
| `surface2` | headers, drawers: one step off `bg` | `editorGroupHeader.tabsBackground` → `sideBar.background` → `activityBar.background` → mix(bg, fg, 0.05) |
| `chrome` | the app's top bar | `titleBar.activeBackground` → `activityBar.background` → `surface2` |
| `accent` | primary buttons, sliders, focus | first of `button.background`, `focusBorder`, `textLink.foreground` with **≥ 3:1** contrast against `bg` → builtin |
| `on_accent` | text on `accent` | `button.foreground` if `accent` came from `button.background` → black or white, whichever has more contrast |
| `link` | links | `textLink.foreground` if **≥ 3:1** against `bg` → `accent` |
| `hover` | row and item hover | `list.hoverBackground` → mix(bg, accent, 0.2) |
| `control` | secondary buttons | `button.secondaryBackground` → mix(bg, fg, 0.15) |
| `info` | | `terminal.ansiBlue` → builtin |
| `success` | | `terminal.ansiGreen` → builtin |
| `warning` | | `terminal.ansiYellow` → builtin |
| `error` | | `errorForeground` → `terminal.ansiRed` → builtin |

## Why accent and link are separate

Before theme-guide, two copies of this mapping disagreed. One took the accent
from `button.background`. The other tried `textLink.foreground` first. They
were squeezing two jobs into one colour. A button fill and a link colour are
different things, and many themes make them different on purpose. So they
are two roles.

## Changing a rule

1. Change this table.
2. Change the expected values in `tests/test_roles.py`, worked out by hand.
3. Change `roles.py` until the tests pass.
