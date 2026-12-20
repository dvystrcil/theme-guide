#!/usr/bin/env python3
"""Turn a VS Code colour theme into an OrcaSlicer theme file (dark-mode UI chrome).

    bin/vscode-theme-to-orca.py THEME.json                    # print the file
    bin/vscode-theme-to-orca.py THEME.json -o theme.json      # write it
    bin/vscode-theme-to-orca.py EXT.vsix --variant 1 -o theme.json

THEME may be a VS Code theme file (JSONC) or a .vsix extension; if the extension has
several themes, pick one with --variant (the list is printed). The file overrides
OrcaSlicer's gDarkColors table, so it shows only in Orca's dark mode. See
docs/targets/orca.md.
"""
import argparse
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))

from themeguide import roles, vsix  # noqa: E402
from themeguide.targets import orca  # noqa: E402


def load(path: pathlib.Path, variant):
    if path.suffix.lower() != ".vsix":
        return roles.load_theme(path.read_text())
    themes = vsix.list_themes(path)
    if variant is None:
        if len(themes) != 1:
            listing = "\n".join(f"  {t['index']}: {t['label']}" for t in themes)
            raise vsix.VsixError(f"this extension has {len(themes)} themes; pick one with --variant N:\n{listing}")
        variant = themes[0]["index"]
    return vsix.load_theme(path, variant)


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    p.add_argument("theme", type=pathlib.Path)
    p.add_argument("-o", "--output", type=pathlib.Path, help="file to write (default: print it)")
    p.add_argument("--variant", type=int, help="which theme of a .vsix (0-based index)")
    a = p.parse_args(argv)

    try:
        theme = roles.vscode_to_roles(load(a.theme, a.variant))
    except vsix.VsixError as e:
        print(f"{a.theme}: {e}", file=sys.stderr)
        return 2
    text = orca.dumps(theme)
    if a.output is None:
        sys.stdout.write(text)
        return 0
    a.output.write_text(text)
    print(f"{a.output}: {theme['name']} ({theme['type']}), {len(orca.SLOTS)} colours", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
