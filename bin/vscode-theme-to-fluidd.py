#!/usr/bin/env python3
"""Turn a VS Code colour theme into a theme-guide block for Fluidd's custom.css.

    bin/vscode-theme-to-fluidd.py THEME.json                      # print the block
    bin/vscode-theme-to-fluidd.py THEME.json --css custom.css     # add or replace it in place
    bin/vscode-theme-to-fluidd.py THEME.json --css custom.css --layout

THEME may be a VS Code theme file (JSONC) or an fc-viewer stored theme. Upload the
result to <printer config>/.fluidd-theme/custom.css and reload Fluidd. See
docs/targets/fluidd.md.
"""
import argparse
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))

from themeguide import roles  # noqa: E402
from themeguide.targets import fluidd  # noqa: E402


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    p.add_argument("theme", type=pathlib.Path)
    p.add_argument("--css", type=pathlib.Path, help="custom.css to update in place (created if missing)")
    p.add_argument("--layout", action="store_true", help="add the opt-in layout layer")
    a = p.parse_args(argv)

    theme = roles.vscode_to_roles(roles.load_theme(a.theme.read_text()))
    block = fluidd.render(theme, layout=a.layout)
    if a.css is None:
        sys.stdout.write(block)
        return 0
    old = a.css.read_text() if a.css.exists() else ""
    a.css.write_text(fluidd.apply(old, block))
    print(f"{a.css}: {theme['name']} ({theme['type']})", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
