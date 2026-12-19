# Target: Fluidd

[Fluidd](https://github.com/fluidd-core/fluidd) is a web UI for Klipper 3D
printers. It has no plugin system, but it loads `.fluidd-theme/custom.css`
from the printer's config folder. `bin/vscode-theme-to-fluidd.py` writes a
marked block for that file.

**Checked on Fluidd 1.39.0.** Every selector below was tested there.
Re-check them when Fluidd changes its markup.

## Install

1. Run `bin/vscode-theme-to-fluidd.py THEME.json --css custom.css`.
2. Upload `custom.css` to `.fluidd-theme/` in the printer's config folder.
3. Set Fluidd's dark mode to match the theme's type.
4. Reload Fluidd.

The block sits between `/* theme-guide:start */` and `/* theme-guide:end */`,
each alone on its own line. A later run replaces only that block. Everything
outside it, such as a community theme's layout rules, stays byte-for-byte the
same. The block goes at the end of the file, so its colours win over earlier
rules.

## Layer 1: colour

Fluidd turns on Vuetify's `customProperties`, so every Vuetify theme colour is
a `--v-<slot>-base` variable on `:root` (`src/plugins/vuetify.ts`). The block
sets them with `!important`, which beats the stylesheet Vuetify writes at
runtime.

| Vuetify slot | Role |
|---|---|
| `primary` | `accent` |
| `anchor` | `link` |
| `secondary` | `line` |
| `info`, `success`, `warning`, `error` | same names |
| `card-heading`, `drawer` | `surface2` |
| `btncolor` | `control` |
| `appbar` | `chrome` |

Three more rules are needed because Vuetify hardcodes these colours:

| Selector | Sets |
|---|---|
| `.theme--<type>.v-application` | text colour → `fg` |
| `.theme--<type>.v-application .v-main` | page background → `bg`, and tints the background image (below) |
| `.theme--<type>.v-data-table … tr:hover` | row hover → `hover` |

**The theme owns the accent.** Fluidd's own "Primary color" setting has no
effect while the block is present.

### Background image

Fluidd puts `.fluidd-theme/background.*` on `.v-main` as an inline
`background-image`. The block sets `background-blend-mode: luminosity` there
with `bg` as the background colour. The image keeps its light and dark shapes
but takes its colour from `bg`, so a community theme's image follows any
palette. On the 1.39.0 bench this turned LH Stinger's teal image into
Retroscope's warm brown.

## Layer 2: shape (glass)

Three knobs. Edit them in the block, or override them in a rule after it:

| Variable | Default | Does |
|---|---|---|
| `--tg-glass-alpha` | `0.6` | how see-through cards are (1 = solid) |
| `--tg-blur` | `12px` | blur behind cards, drawer and top bar; menus get 3× |
| `--tg-radius` | `12px` | card and menu corner radius |

Cards use `rgb(var(--tg-bg-rgb) / var(--tg-glass-alpha))`, so the background
image shows through, blurred.

## Layer 3: layout (opt-in, `--layout`)

| Selector | Does | Why this selector |
|---|---|---|
| `.app-btn-group--divided > .app-btn.flex-grow-1` | macro buttons fit their label instead of stretching | Macro buttons (`MacroBtn.vue`) sit in a *divided* button group. The bare `.app-btn.flex-grow-1` also matches the tool-change buttons (`ToolChangeCommands.vue`), and on the 1.39.0 bench they collapsed to 20 px. |

## Not reachable from CSS

| Part | Why | Way forward |
|---|---|---|
| Chart grid and label colours | ECharts draws them from code, by dark/light only (`src/store/charts/getters.ts`) | needs a Fluidd change |
| File editor syntax colours | Monaco makes up its token class names at runtime | needs a Fluidd change (`setupMonaco.ts` themes) |
| Background image colours | it is an image (`.fluidd-theme/background.*`) | tinted instead: see below |

## Test bench

Run Fluidd locally (`pnpm dev` in a checkout of the pinned version) and point
it at a printer's Moonraker. Inject the block into the page with the browser's
dev tools. The printer stays unchanged, and a reload undoes the test.
