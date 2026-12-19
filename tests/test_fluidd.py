"""roles -> the Fluidd custom.css block, and putting that block into an existing custom.css."""
import pathlib
import subprocess
import sys
import tempfile
import unittest

from themeguide import roles
from themeguide.targets import fluidd

FIX = pathlib.Path(__file__).parent / "fixtures"
ROOT = pathlib.Path(__file__).parent.parent


def theme(name):
    return roles.vscode_to_roles(roles.load_theme((FIX / name).read_text()))


class Render(unittest.TestCase):
    def test_dark_maps_vuetify_slots(self):
        css = fluidd.render(theme("full-dark.jsonc"))
        self.assertIn("--v-primary-base: #e0a040 !important;", css)
        self.assertIn("--v-anchor-base: #60a0e0 !important;", css)
        self.assertIn("--v-error-base: #f06060 !important;", css)
        self.assertIn(".theme--dark", css)
        self.assertNotIn(".theme--light", css)

    def test_light_theme_scopes_to_light(self):
        css = fluidd.render(theme("sparse-light.json"))
        self.assertIn(".theme--light", css)
        self.assertNotIn(".theme--dark", css)

    def test_glass_knobs_present(self):
        css = fluidd.render(theme("full-dark.jsonc"))
        for knob in ("--tg-glass-alpha", "--tg-blur", "--tg-radius"):
            self.assertIn(knob, css)

    def test_glass_default_alpha(self):
        self.assertIn("--tg-glass-alpha: 0.6;", fluidd.render(theme("full-dark.jsonc")))

    def test_background_image_is_tinted_with_bg(self):
        # Fluidd puts .fluidd-theme/background.* on .v-main as an inline background-image.
        # luminosity keeps the image's light and dark but takes hue from the bg colour.
        css = fluidd.render(theme("full-dark.jsonc"))
        self.assertIn(".theme--dark.v-application .v-main { background-color: var(--tg-bg) !important;"
                      " background-blend-mode: luminosity; }", css)

    def test_layout_layer_is_opt_in(self):
        self.assertNotIn(".app-btn.flex-grow-1", fluidd.render(theme("full-dark.jsonc")))
        self.assertIn(".app-btn.flex-grow-1", fluidd.render(theme("full-dark.jsonc"), layout=True))

    def test_layout_targets_macro_buttons_only(self):
        # Tool-change buttons (ToolChangeCommands.vue) are also .app-btn.flex-grow-1; they
        # collapsed to 20 px on the Fluidd 1.39.0 bench. Macro buttons sit in a divided group.
        css = fluidd.render(theme("full-dark.jsonc"), layout=True)
        self.assertIn(".app-btn-group--divided > .app-btn.flex-grow-1", css)
        self.assertNotRegex(css, r"(?m)^\.app-btn\.flex-grow-1")

    def test_block_is_wrapped_in_markers(self):
        css = fluidd.render(theme("full-dark.jsonc"))
        self.assertTrue(css.startswith(fluidd.START))
        self.assertTrue(css.rstrip().endswith(fluidd.END))

    def test_hostile_theme_cannot_inject_css(self):
        css = fluidd.render(theme("hostile.json"))
        for bad in ("display: none", "url(", "<script", "</style>"):
            self.assertNotIn(bad, css)


class Apply(unittest.TestCase):
    EXISTING = ".v-card {\n  border-radius: 1em;\n}\n"

    def test_appends_when_no_block(self):
        block = fluidd.render(theme("full-dark.jsonc"))
        out = fluidd.apply(self.EXISTING, block)
        self.assertTrue(out.startswith(self.EXISTING))
        self.assertIn(block, out)

    def test_rerun_replaces_only_the_block(self):
        a = fluidd.render(theme("full-dark.jsonc"))
        b = fluidd.render(theme("sparse-light.json"))
        once = fluidd.apply(self.EXISTING + "\n/* after */\n", a)
        twice = fluidd.apply(once, b)
        self.assertEqual(twice, fluidd.apply(self.EXISTING + "\n/* after */\n", b))
        self.assertNotIn("#e0a040", twice)

    def test_marker_text_inside_a_rule_is_not_a_marker(self):
        css = '.x { content: "' + fluidd.START + '"; }\n'  # full marker text, but not alone on its line
        out = fluidd.apply(css, fluidd.render(theme("full-dark.jsonc")))
        self.assertTrue(out.startswith(css))

    def test_two_blocks_is_an_error(self):
        block = fluidd.render(theme("full-dark.jsonc"))
        with self.assertRaises(ValueError):
            fluidd.apply(block + "\n" + block, block)


class Cli(unittest.TestCase):
    def test_writes_custom_css_in_place(self):
        with tempfile.TemporaryDirectory() as d:
            css = pathlib.Path(d) / "custom.css"
            css.write_text(".keep{}\n")
            subprocess.run([sys.executable, "-I", str(ROOT / "bin/vscode-theme-to-fluidd.py"),
                            str(FIX / "full-dark.jsonc"), "--css", str(css)], check=True)
            out = css.read_text()
            self.assertTrue(out.startswith(".keep{}\n"))
            self.assertIn("--v-primary-base: #e0a040 !important;", out)


if __name__ == "__main__":
    unittest.main()
