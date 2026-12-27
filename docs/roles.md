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
| `info` | neutral notice | `terminal.ansiBlue` → builtin |
| `success` | it worked | `terminal.ansiGreen` → builtin |
| `warning` | needs attention | `terminal.ansiYellow` → builtin |
| `error` | it failed | `errorForeground` → `terminal.ansiRed` → builtin |

## Status colours

**Colour is never the only signal.** About 1 in 12 men are colour-blind, and an
imported theme can replace the colours below with any others. So every app that
uses these roles must follow these rules
([WCAG 2.2 SC 1.4.1](https://www.w3.org/WAI/WCAG22/Understanding/use-of-color.html)):

- Pair each status colour with an icon that has its own shape, or with a text label.
  Four dots of the same shape in different colours do not count.
- In charts, label lines and bars directly. Where labels do not fit, vary the line
  style or the marker shape as well as the colour.

The built-in values are only the second line of defence:

| Role | Dark | Light |
|---|---|---|
| `info` | `#3c89e5` | `#1989e9` |
| `success` | `#00c894` | `#186a02` |
| `warning` | `#ff950b` | `#c27400` |
| `error` | `#f44933` | `#ce0b45` |

`tests/test_roles.py` checks two things in both palettes:

- **Contrast:** each one reaches 3:1 against `bg`
  ([SC 1.4.11](https://www.w3.org/WAI/WCAG22/Understanding/non-text-contrast.html)).
  That is enough for icons and marks. Body text needs 4.5:1, which `info` and
  `warning` do not reach on light, so write status text in `fg`.
- **Distance:** each pair stays at least **10** apart under simulated protan, deutan
  and tritan colour blindness. The unit is OKLab distance × 100, after the
  [Machado 2009](https://www.inf.ufrgs.br/~oliveira/pubs_files/CVD_Simulation/CVD_Simulation.html)
  simulation at full severity.

**Why 10.** It is a project choice, not a standard. The old green and red were 2.6
apart under deutan simulation. Light palettes have little room: a sampled search
(recognisable blue, green, orange and red; 3:1 for all, 4.5:1 for `success` and
`error`) found nothing much above 12, and only with a near-black green. 10 keeps
the hues recognisable. The values are close to the smallest change from the old ones that
passes.

A simulation finds problems. It does not prove that the colours work for real
people, and nobody has tested these with colour-blind users.

An imported theme's own status colours are used as they are. The web page checks their
distance with the same simulation and the same minimum of 10, for normal vision too. It
names each pair that is too close, and it can show the preview as protan, deutan or tritan.
It never changes the exported files. The page does not check their contrast, and the
command-line tools check neither.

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
