"""roles -> the OrcaSlicer theme file that overrides gDarkColors. See docs/targets/orca.md."""
import io
import json
import pathlib
import re
import subprocess
import sys
import tempfile
import unittest
import zipfile

from themeguide import roles
from themeguide.targets import orca

FIX = pathlib.Path(__file__).parent / "fixtures"
ROOT = pathlib.Path(__file__).parent.parent
CLI = ROOT / "bin" / "vscode-theme-to-orca.py"
HEX = re.compile(r"#[0-9A-F]{6}")

# Every light-mode key of gDarkColors in OrcaSlicer's src/slic3r/GUI/Widgets/StateColor.cpp
# (dvystrcil/OrcaSlicer, baseline-2.5.0). A key outside this set would never match anything.
GDARK_KEYS = {
    "#009688", "#1F8EEA", "#FF6F00", "#D01B1B", "#262E30", "#DFDFDF", "#D4D4D4", "#6B6A6A",
    "#26A69A", "#6B6B6A", "#2C2C2E", "#6B6B6B", "#ACACAC", "#EEEEEE", "#E8E8E8", "#323A3D",
    "#FFFFFF", "#F8F8F8", "#F1F1F1", "#3B4446", "#CECECE", "#DBFDD5", "#000000", "#F4F4F4",
    "#DBDBDB", "#EDFAF2", "#323A3C", "#303A3C", "#FEFFFF", "#A6A9AA", "#363636", "#F0F0F1",
    "#9E9E9E", "#D7E8DE", "#2B3436", "#ABABAB", "#D9D9D9", "#FFFEFE", "#EBF9F0", "#BFE1DE",
    "#E5F0EE",
}
# Commented "???" or "Not Used anymore" in that table, or not commented at all: left stock.
UNMAPPED = {"#1F8EEA", "#D01B1B", "#2C2C2E", "#E8E8E8", "#F4F4F4", "#9E9E9E",
            "#DBFDD5", "#EDFAF2", "#D7E8DE", "#2B3436", "#ABABAB", "#EBF9F0"}


def theme(name):
    return roles.vscode_to_roles(roles.load_theme((FIX / name).read_text()))


class Render(unittest.TestCase):
    def test_orca_accent_slots(self):
        d = orca.render(theme("full-dark.jsonc"))["dark_colors"]
        self.assertEqual(d["#009688"], "#E0A040")  # ORCA color <- accent (button.background)
        r = theme("full-dark.jsonc")["roles"]
        self.assertEqual(d["#26A69A"], roles.mix(r["accent"], r["fg"], 0.15).upper())  # accent hover

    def test_orca_background_slots(self):
        d = orca.render(theme("full-dark.jsonc"))["dark_colors"]
        self.assertEqual(d["#FFFFFF"], "#202020")  # window background <- bg
        self.assertEqual(d["#3B4446"], "#101010")  # top bar <- chrome (titleBar.activeBackground)

    def test_orca_text_slots(self):
        d = orca.render(theme("full-dark.jsonc"))["dark_colors"]
        self.assertEqual(d["#000000"], "#E0E0E0")  # main text <- fg
        self.assertEqual(d["#262E30"], "#E0E0E0")  # button / input text <- fg
        self.assertEqual(d["#6B6B6A"], "#A0A0A0")  # input box side text <- muted

    def test_orca_borders_and_buttons(self):
        d = orca.render(theme("full-dark.jsonc"))["dark_colors"]
        self.assertEqual(d["#EEEEEE"], "#404040")  # separator <- line (panel.border)
        self.assertEqual(d["#DBDBDB"], "#404040")  # input border <- line
        self.assertEqual(d["#DFDFDF"], "#3C3C3C")  # button bg <- control (#ffffff20 over #202020)

    def test_orca_accent_tints_are_mixes(self):
        t = theme("full-dark.jsonc")
        d = orca.render(t)["dark_colors"]
        r = t["roles"]
        self.assertEqual(d["#BFE1DE"], roles.mix(r["bg"], r["accent"], 0.25).upper())
        self.assertEqual(d["#E5F0EE"], roles.mix(r["bg"], r["accent"], 0.10).upper())

    def test_orca_keys_are_gdarkcolors_keys(self):
        for f in sorted(FIX.glob("*.json*")):
            with self.subTest(fixture=f.name):
                d = orca.render(theme(f.name))["dark_colors"]
                self.assertLessEqual(set(d), GDARK_KEYS)
                self.assertEqual(set(d) & UNMAPPED, set())
                self.assertEqual(set(d), GDARK_KEYS - UNMAPPED - {"#FF6F00"})

    def test_orca_values_are_uppercase_hex(self):
        for f in sorted(FIX.glob("*.json*")):
            with self.subTest(fixture=f.name):
                for k, v in orca.render(theme(f.name))["dark_colors"].items():
                    self.assertRegex(k, HEX)
                    self.assertRegex(v, HEX)
                    self.assertEqual(len(v), 7)

    def test_orca_header(self):
        out = orca.render(theme("full-dark.jsonc"))
        self.assertEqual(out["theme_guide"], {"source": "Fixture Full Dark", "version": 1})
        self.assertEqual(list(out), ["theme_guide", "dark_colors"])

    def test_orca_light_theme_still_themes_dark_mode(self):
        d = orca.render(theme("sparse-light.json"))["dark_colors"]
        t = theme("sparse-light.json")
        self.assertEqual(d["#FFFFFF"], t["roles"]["bg"].upper())

    def test_orca_dumps_is_json_with_newline(self):
        s = orca.dumps(theme("hostile.json"))
        self.assertTrue(s.endswith("}\n"))
        self.assertEqual(json.loads(s), orca.render(theme("hostile.json")))


def vsix_bytes(themes):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        pkg = {"contributes": {"themes": [{"label": n, "uiTheme": "vs-dark", "path": f"./themes/{i}.json"}
                                          for i, (n, _) in enumerate(themes)]}}
        z.writestr("extension/package.json", json.dumps(pkg))
        for i, (_, body) in enumerate(themes):
            z.writestr(f"extension/themes/{i}.json", body)
    return buf.getvalue()


class Cli(unittest.TestCase):
    def run_cli(self, *args):
        return subprocess.run([sys.executable, str(CLI), *map(str, args)], capture_output=True, text=True)

    def test_orca_cli_writes_file(self):
        with tempfile.TemporaryDirectory() as d:
            out = pathlib.Path(d) / "theme.json"
            r = self.run_cli(FIX / "full-dark.jsonc", "-o", out)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertEqual(out.read_text(), orca.dumps(theme("full-dark.jsonc")))

    def test_orca_cli_prints_without_o(self):
        r = self.run_cli(FIX / "full-dark.jsonc")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stdout, orca.dumps(theme("full-dark.jsonc")))

    def test_orca_cli_reads_vsix(self):
        body = (FIX / "full-dark.jsonc").read_text()
        with tempfile.TemporaryDirectory() as d:
            v = pathlib.Path(d) / "x.vsix"
            v.write_bytes(vsix_bytes([("Only", body)]))
            r = self.run_cli(v)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertEqual(json.loads(r.stdout)["dark_colors"]["#009688"], "#E0A040")

    def test_orca_cli_vsix_needs_variant_when_several(self):
        body = (FIX / "full-dark.jsonc").read_text()
        light = (FIX / "sparse-light.json").read_text()
        with tempfile.TemporaryDirectory() as d:
            v = pathlib.Path(d) / "x.vsix"
            v.write_bytes(vsix_bytes([("Dark one", body), ("Light one", light)]))
            r = self.run_cli(v)
            self.assertNotEqual(r.returncode, 0)
            self.assertIn("Light one", r.stderr)
            r = self.run_cli(v, "--variant", "1")
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertEqual(json.loads(r.stdout)["dark_colors"]["#FFFFFF"], theme("sparse-light.json")["roles"]["bg"].upper())

    def test_orca_cli_vsix_rejects_path_outside_extension(self):
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w") as z:
            z.writestr("extension/package.json", json.dumps(
                {"contributes": {"themes": [{"label": "x", "path": "../../etc/x.json"}]}}))
        with tempfile.TemporaryDirectory() as d:
            v = pathlib.Path(d) / "x.vsix"
            v.write_bytes(buf.getvalue())
            r = self.run_cli(v)
            self.assertNotEqual(r.returncode, 0)
            self.assertIn("outside", r.stderr)


if __name__ == "__main__":
    unittest.main()
