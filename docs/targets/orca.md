# Target: OrcaSlicer

[OrcaSlicer](https://github.com/SoftFever/OrcaSlicer) is a desktop slicer
(wxWidgets). It has no theme file. But nearly all of its UI chrome passes
through one table: `gDarkColors` in `src/slic3r/GUI/Widgets/StateColor.cpp`.
In dark mode, Orca swaps each light-mode colour (the key) for a dark-mode
colour (the value). `bin/vscode-theme-to-orca.py` writes a file with new
values for that table. A reader in the fork
([dvystrcil/OrcaSlicer](https://github.com/dvystrcil/OrcaSlicer)) applies the
file over the table at startup. Stock OrcaSlicer ignores the file.

**Checked against `gDarkColors` on the fork's `baseline-2.5.0` branch.**
Re-check the keys and their comments when Orca changes that table.

## Scope (v1)

- **Dark mode only.** The table is read only when Orca's dark mode is on. In
  light mode, Orca looks stock.
- **A light VS Code theme still gives a file.** Its colours go into Orca's
  *dark mode*, so Orca shows a light UI while its dark-mode setting is on.
- **UI chrome only.** The 3D view (ImGui) and the teal in the SVG icons do
  not use this table. They stay stock.

## Install

**Only the dvystrcil/OrcaSlicer fork reads this file**
([dvystrcil/OrcaSlicer#13](https://github.com/dvystrcil/OrcaSlicer/issues/13)).
Stock OrcaSlicer ignores it.

1. Run `bin/vscode-theme-to-orca.py THEME.json -o theme.json`.
2. Copy `theme.json` into OrcaSlicer's data folder. Help → Show Configuration Folder opens it.
3. If you start Orca with `--datadir DIR`, copy the file into `DIR` instead.
4. Turn on Orca's dark mode. Only dark mode is themed. On Linux and macOS,
   see [Dark mode on Linux and macOS](#dark-mode-on-linux-and-macos).
5. Restart Orca. It reads the file only at startup.

### Dark mode on Linux and macOS

Only the Windows build has the "Enable dark Mode" switch in Preferences
(`#ifdef _WIN32` in `src/slic3r/GUI/Preferences.cpp`). On Linux and macOS,
Orca sets `dark_color_mode` from the system appearance at every start
(`wxSystemSettings::GetAppearance().IsDark()` in `GUI_App.cpp`). Stock
OrcaSlicer does the same. So an edit to `dark_color_mode` in `OrcaSlicer.conf`
is lost at the next start.

- **macOS:** set the system appearance to Dark.
- **Linux:** use a dark GTK theme. To make only Orca dark, start it with
  `GTK_THEME` set to a dark theme that is installed, for example
  `GTK_THEME=Adwaita:dark orca-slicer` or `GTK_THEME=Yaru-dark` on Ubuntu.
  Put the variable in the launcher script or the `.desktop` file's `Exec=`
  line (`Exec=env GTK_THEME=Adwaita:dark …`).

THEME may also be a local `.vsix` extension. If the extension holds several
themes, the script lists them; pick one with `--variant N`. The web page
offers the same file as "Download Orca theme.json".

## File format

```json
{
  "theme_guide": {"source": "<theme name>", "version": 1},
  "dark_colors": {"#009688": "#RRGGBB", "#26A69A": "#RRGGBB", "...": "..."}
}
```

- Each key of `dark_colors` is a light-mode key of `gDarkColors`, uppercase
  `#RRGGBB`, written exactly as in that table.
- Each value is the themed dark-mode colour, uppercase `#RRGGBB`.
- A key that is not in the file keeps Orca's stock dark colour.
- `version` changes only if the format changes in a way an old reader would
  get wrong.

## Slots mapped

`mix(a, b, t)` goes from `a` (t = 0) to `b` (t = 1), as in
[roles.md](../roles.md). The "Job" column paraphrases the comment beside each
key in `StateColor.cpp`.

| Key | Job | Rule |
|---|---|---|
| `#009688` | Orca accent | `accent` |
| `#26A69A` | accent hover, confirm button hover | mix(`accent`, `fg`, 0.15) |
| `#262E30` | button text, input text | `fg` |
| `#DFDFDF` | button background | `control` |
| `#D4D4D4` | button background on hover | mix(`control`, `fg`, 0.1) |
| `#6B6A6A` | button dimmed text | mix(`muted`, `bg`, 0.2) |
| `#6B6B6A` | input box side text | `muted` |
| `#6B6B6B` | disabled text | mix(`muted`, `bg`, 0.35) |
| `#ACACAC` | disabled text on boxes, dimmed elements | mix(`muted`, `bg`, 0.6) |
| `#EEEEEE` | separator line, title line | `line` |
| `#323A3D` | softer text | mix(`fg`, `bg`, 0.1) |
| `#FFFFFF` | window background | `bg` |
| `#F8F8F8` | sidebar title bar, gradient top | `surface2` |
| `#F1F1F1` | sidebar title bar, gradient bottom | mix(`surface2`, `bg`, 0.5) |
| `#3B4446` | top bar, main tab bar | `chrome` |
| `#CECECE` | sidebar panel background | mix(`surface2`, `fg`, 0.15) |
| `#000000` | main text | `fg` |
| `#DBDBDB` | input and combo box border | `line` |
| `#323A3C` | search list text | `fg` |
| `#303A3C` | object table column header text, static box border | mix(`fg`, `bg`, 0.1) |
| `#FEFFFF` | side tab bar background | `surface2` |
| `#A6A9AA` | separator | `line` |
| `#363636` | sidebar parameter label, sidebar tab text | `muted` |
| `#F0F0F1` | disabled element background | mix(`bg`, `fg`, 0.04) |
| `#D9D9D9` | toggle button track | `control` |
| `#FFFEFE` | toggle button thumb | mix(`fg`, `bg`, 0.15) |
| `#BFE1DE` | dropdown checked item background (accent at 25 %) | mix(`bg`, `accent`, 0.25) |
| `#E5F0EE` | combo / dropdown focused background (accent at 10 %) | mix(`bg`, `accent`, 0.1) |

The table lives in `themeguide/targets/orca.py` (`SLOTS`), and
`web/orca.js` is a copy of it. `tests/test_web_parity.py` checks that both
write the same bytes.

Why the derived shades:

- **Accent hover** is the accent moved 15 % toward `fg`. Stock Orca's dark
  hover is lighter than its accent, and `fg` is the light end in a dark theme.
- **Dimmed and disabled text** step from `muted` toward `bg` (20 %, 35 %,
  60 %), in the same order as the stock values get darker.
- **The two accent tints** follow the comments in the table: the accent at
  25 % and 10 % over `bg`.
- **Several keys get the same colour** (`fg` for four text keys, `line` for
  three border keys). Stock Orca already shares values the same way.

## Slots left stock

The table has 41 keys (a commented-out `#F0F0F0` line is not one). 28 are mapped above, and these 13 stay stock:

| Key | Why |
|---|---|
| `#1F8EEA`, `#D01B1B`, `#2C2C2E`, `#E8E8E8`, `#F4F4F4`, `#9E9E9E` | commented `???` in the table: their job is unknown |
| `#DBFDD5`, `#EDFAF2`, `#D7E8DE`, `#2B3436` | commented "Not used anymore" |
| `#ABABAB`, `#EBF9F0` | no comment (`#ABABAB` maps to itself) |
| `#FF6F00` | "Secondary color": Orca's orange. Its uses are not one role (not a warning, not a link), so it is left out until checked in the app. |

## Not reachable from this table

| Part | Why |
|---|---|
| 3D view | ImGui draws it with its own colours |
| Icons | about 500 SVG files with the teal written into them |
| Light mode | the table is read only in dark mode |
| Colours not in the table | a widget that uses a colour with no `gDarkColors` key is not swapped |

## Notes for the reader

- Orca also builds the reverse table (`lightModeColorFor`) from
  `gDarkColors`. Several keys share one value here, as in stock, so a reverse
  lookup of that value finds only one of them.
