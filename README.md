# theme-guide

One colour language for my open source UIs, with **VS Code colour themes** as the
input format. VS Code's theme spec is well thought out, well documented and has
thousands of themes. If you already have a theme you like, you can use it here.

theme-guide maps a VS Code theme onto a small set of **roles** (background,
text, accent, link, hover, status colours…). Then each app (a **target**) maps
those roles onto its own UI.

```
VS Code theme (.json / .jsonc)  →  roles  →  target (Fluidd custom.css, OrcaSlicer theme.json, …)
```

- [docs/roles.md](docs/roles.md): the roles and the exact rules that pick each one.
- [docs/targets/fluidd.md](docs/targets/fluidd.md): Fluidd, the Klipper web UI.
- [docs/targets/orca.md](docs/targets/orca.md): OrcaSlicer's UI chrome in dark mode (read only by the dvystrcil/OrcaSlicer fork).

## Quick start: Fluidd

**In the browser:** open the theme page at **https://dvystrcil.github.io/theme-guide/** (or run
it yourself from `web/`). Paste a theme's link from
[vscodethemes.com](https://vscodethemes.com/) or [Open VSX](https://open-vsx.org/?category=Themes),
or a bare `publisher.extension`. The page downloads the extension from Open VSX and lets you pick a
variant if it has several. You can also drop in a theme `.json`. The page warns you if the theme's
status colours are hard to tell apart with colour blindness, and can show the preview that way
([how it is checked](docs/roles.md#status-colours)). Check the preview, then
download `custom.css`. The page can also send it straight to your printer. It reads the printer's
current `custom.css` first and only adds or replaces the theme-guide block. To run the page
yourself:

```bash
python3 -m http.server 8765 -d web     # then open http://localhost:8765
```

**Sending to a printer only works from a copy you run yourself** (`localhost`, `*.local`, `*.lan`).
Many setups already allow those in Moonraker's `cors_domains` (check yours in `moonraker.conf`); then nothing on the printer changes. The
hosted page offers download only. Letting it send would mean adding `dvystrcil.github.io` to
`cors_domains`, which hands every page on that origin the printer, because Moonraker trusts LAN
clients without a login.

**From the command line:**

```bash
bin/vscode-theme-to-fluidd.py my-theme.json --css custom.css            # add or update the block
bin/vscode-theme-to-fluidd.py my-theme.json --css custom.css --layout   # plus opt-in layout tweaks
```

Upload `custom.css` to `.fluidd-theme/` in your printer's config folder, then
reload Fluidd. If a `custom.css` is already there (a community theme), the
block is added at the end. Later runs replace only the block.

## Quick start: OrcaSlicer

```bash
bin/vscode-theme-to-orca.py my-theme.json -o theme.json        # a theme file
bin/vscode-theme-to-orca.py my-theme.vsix --variant 0 -o theme.json   # or a local .vsix
```

The file overrides OrcaSlicer's dark-mode colour table (`gDarkColors`), so it shows only with
Orca's dark mode on, and only in the [dvystrcil/OrcaSlicer](https://github.com/dvystrcil/OrcaSlicer/issues/13) fork, which reads it
at startup from Orca's data folder (Help → Show Configuration Folder, or `--datadir`). The 3D view and icons stay stock. The web
page has the same download. See [docs/targets/orca.md](docs/targets/orca.md).

## Principles

These come from untangling a community Fluidd theme. Each one fixes a problem we hit.

| Rule | Because |
|---|---|
| **Three layers: colour, shape, layout.** Each can change without touching the others. | A file that mixes them can't be recoloured without breaking layout. |
| **Colours come only from roles.** No hand-written colour values in a target. | Recolouring means changing one theme file, not 30 rules. |
| **Short selectors on stable classes**, each one named in the target doc with the app version it was checked on. | Long selector chains break silently when the app's markup changes. |
| **Layout is opt-in and scoped.** No global overrides like `.text-right { text-align: center }`. | Global tweaks change parts of the UI nobody meant to touch. |
| **Dark and light both**, chosen by the theme's `type`. | A dark-only theme leaves light mode half-styled. |
| **Files only.** Never restore an app's settings database to install a theme. | A restore overwrites the user's own settings. |
| **Every colour is parsed and re-written as `#rrggbb`.** Anything else in a theme is ignored. | A theme file is untrusted input that ends up in CSS. |
| **Color is never the only signal.** Every status colour comes with an icon, a label or a shape ([how](docs/roles.md#status-colours)). | About 1 in 12 men are colour-blind, and an imported theme can bring any colours. |
| **Accent and link must reach 3:1 contrast** against the background, or the next candidate is used. | Some themes have button colours that vanish into the background. |

## Tests

```bash
python3 -m unittest discover -s tests
```

Theme import (`web/vsix.js`) is ported from fc-viewer's server-side importer, with the same
limits: Open VSX hosts only (checked again after redirects), capped downloads and members, paths
kept inside `extension/`, and nothing from the extension runs. It uses Open VSX only. The VS Code
Marketplace is left out because its terms of use are understood to limit downloads to
Microsoft's own products (**unverified**; check before adding it). Its tests are
`tests/web/vsix.test.mjs`, which build `.vsix` files in memory and use a fake `fetch`.

`tests/test_web_parity.py` runs the browser modules (`web/roles.js`, `web/fluidd.js`, `web/orca.js`) under Node
and checks they give byte-identical results to the Python ones for every fixture, so the page and
the CLI cannot drift apart. It also checks that the colour-blindness simulation in
`web/colorblind.js` matches the one in `tests/test_roles.py`. It is skipped when `node` is not installed.

`tests/web/colorblind.test.mjs` runs the real `web/app.js` on a small stand-in for the browser's DOM
(`tests/web/fakepage.mjs`). It checks the warning, and that no preview mode changes a download.

The fixtures in `tests/fixtures/` are synthetic themes written for this repo.
The expected role values in the tests were worked out by hand from
[docs/roles.md](docs/roles.md).

## Origin

The JSONC reader and colour maths come from
[fc-viewer](https://github.com/dvystrcil/fc-viewer) and
[orca-config-cloud](https://github.com/dvystrcil/orca-config-cloud), which each
had their own copy. theme-guide is meant to become the one shared spec those
projects test against.

## Licence

[MIT](LICENSE). Themes you convert keep their own licences.
