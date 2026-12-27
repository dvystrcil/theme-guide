"""VS Code theme -> theme-guide roles. Expected values are worked by hand from docs/roles.md."""
import itertools
import pathlib
import re
import unittest

from themeguide import roles

FIX = pathlib.Path(__file__).parent / "fixtures"


def load(name):
    return roles.load_theme((FIX / name).read_text())


class Jsonc(unittest.TestCase):
    def test_comments_and_trailing_commas(self):
        t = load("full-dark.jsonc")
        self.assertEqual(t["name"], "Fixture Full Dark")

    def test_double_slash_inside_string_is_kept(self):
        t = load("full-dark.jsonc")
        self.assertEqual(t["colors"]["note"], "a // inside a string is not a comment")


class FullDark(unittest.TestCase):
    def setUp(self):
        self.r = roles.vscode_to_roles(load("full-dark.jsonc"))

    def test_type(self):
        self.assertEqual(self.r["type"], "dark")

    def test_every_role(self):
        self.assertEqual(self.r["roles"], {
            "bg": "#202020", "fg": "#e0e0e0", "muted": "#a0a0a0", "line": "#404040",
            "surface2": "#181818", "chrome": "#101010",
            "accent": "#e0a040", "on_accent": "#101010", "link": "#60a0e0",
            "hover": "#504028",    # #e0a04040 flattened over #202020
            "control": "#3c3c3c",  # #ffffff20 flattened over #202020
            "info": "#6090f0", "success": "#60c060", "warning": "#e0c040", "error": "#f06060",
        })


class SparseLight(unittest.TestCase):
    def setUp(self):
        self.r = roles.vscode_to_roles(load("sparse-light.json"))

    def test_type(self):
        self.assertEqual(self.r["type"], "light")

    def test_derived_and_builtin_fallbacks(self):
        r = self.r["roles"]
        self.assertEqual(r["muted"], "#4d4d4d")     # mix(fg, bg, 0.3)
        self.assertEqual(r["line"], "#cccccc")      # mix(fg, bg, 0.8)
        self.assertEqual(r["surface2"], "#f2f2f2")  # mix(bg, fg, 0.05)
        self.assertEqual(r["chrome"], "#f2f2f2")    # = surface2
        self.assertEqual(r["accent"], roles.BUILTIN["light"]["accent"])
        self.assertEqual(r["on_accent"], "#ffffff")  # best contrast on #0b6e4f
        self.assertEqual(r["link"], r["accent"])
        self.assertEqual(r["hover"], "#cee2dc")     # mix(bg, accent, 0.2)
        self.assertEqual(r["control"], "#d9d9d9")   # mix(bg, fg, 0.15)
        self.assertEqual(r["error"], roles.BUILTIN["light"]["error"])


class LowContrastAccent(unittest.TestCase):
    def setUp(self):
        self.r = roles.vscode_to_roles(load("low-contrast-accent.json"))

    def test_type_inferred_from_background(self):
        self.assertEqual(self.r["type"], "dark")

    def test_skips_accent_below_3_to_1(self):
        self.assertEqual(self.r["roles"]["accent"], "#40c0a0")  # focusBorder, not #252525
        self.assertEqual(self.r["roles"]["on_accent"], "#000000")
        self.assertEqual(self.r["roles"]["link"], "#40c0a0")


class Hostile(unittest.TestCase):
    def test_non_hex_values_fall_back_to_builtins(self):
        r = roles.vscode_to_roles(load("hostile.json"))["roles"]
        d = roles.BUILTIN["dark"]
        self.assertEqual((r["bg"], r["fg"], r["accent"]), (d["bg"], d["fg"], d["accent"]))

    def test_every_role_is_plain_hex(self):
        for name in ("full-dark.jsonc", "sparse-light.json", "low-contrast-accent.json", "hostile.json"):
            for k, v in roles.vscode_to_roles(load(name))["roles"].items():
                self.assertRegex(v, r"^#[0-9a-f]{6}$", f"{name}: {k}")

    def test_name_is_safe_for_a_css_comment(self):
        name = roles.vscode_to_roles(load("hostile.json"))["name"]
        self.assertNotIn("*/", name)
        self.assertNotIn("<", name)


STATUS = ("info", "success", "warning", "error")


class StatusContrast(unittest.TestCase):
    def test_builtin_status_colours_reach_3_to_1_against_bg(self):  # WCAG 2.2 SC 1.4.11
        for ty, pal in roles.BUILTIN.items():
            for k in STATUS:
                with self.subTest(palette=ty, role=k):
                    self.assertGreaterEqual(roles.contrast(pal[k], pal["bg"]), roles.MIN_CONTRAST)


# Machado, Oliveira & Fernandes 2009, severity 1.0, applied to linear RGB:
# https://www.inf.ufrgs.br/~oliveira/pubs_files/CVD_Simulation/CVD_Simulation.html
SIMULATIONS = {
    "protan": ((0.152286, 1.052583, -0.204868), (0.114503, 0.786281, 0.099216), (-0.003882, -0.048116, 1.051998)),
    "deutan": ((0.367322, 0.860646, -0.227968), (0.280085, 0.672501, 0.047413), (-0.011820, 0.042940, 0.968881)),
    "tritan": ((1.255528, -0.076749, -0.178779), (-0.078411, 0.930809, 0.147602), (0.004733, 0.691367, 0.303900)),
}
# linear sRGB -> OKLab: https://bottosson.github.io/posts/oklab/
_LMS = ((0.4122214708, 0.5363325363, 0.0514459929), (0.2119034982, 0.6806995451, 0.1073969566),
        (0.0883024619, 0.2817188376, 0.6299787005))
_LAB = ((0.2104542553, 0.7936177850, -0.0040720468), (1.9779984951, -2.4285922050, 0.4505937099),
        (0.0259040371, 0.7827717662, -0.8086757660))
MIN_DISTANCE = 10  # why 10: docs/roles.md, "Status colours"


def _times(m, v):
    return [sum(a * b for a, b in zip(row, v)) for row in m]


def simulated_distance(a, b, kind):
    """OKLab distance x100 between two colours as someone with this colour blindness sees them"""
    def lab(c):
        srgb = [v / 255 for v in roles.parse_color(c)[:3]]
        lin = [v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in srgb]
        seen = [min(1, max(0, v)) for v in _times(SIMULATIONS[kind], lin)]
        return _times(_LAB, [v ** (1 / 3) for v in _times(_LMS, seen)])
    return 100 * sum((x - y) ** 2 for x, y in zip(lab(a), lab(b))) ** 0.5


class StatusColorBlind(unittest.TestCase):
    def test_simulation_flags_a_known_bad_pair(self):  # the green and red this check was written for
        self.assertAlmostEqual(simulated_distance("#4caf50", "#ff5252", "deutan"), 2.6, places=1)

    def test_every_builtin_status_pair_stays_apart(self):
        for ty, pal in roles.BUILTIN.items():
            for (a, b), kind in itertools.product(itertools.combinations(STATUS, 2), SIMULATIONS):
                with self.subTest(palette=ty, pair=f"{a}/{b}", sim=kind):
                    self.assertGreaterEqual(simulated_distance(pal[a], pal[b], kind), MIN_DISTANCE)


class WebPageDefaults(unittest.TestCase):
    def test_style_css_starts_with_the_builtin_dark_status_colours(self):
        css = (FIX.parent.parent / "web" / "style.css").read_text()
        for k in STATUS:
            self.assertEqual(re.search(rf"--tg-{k}: (#[0-9a-f]{{6}});", css).group(1), roles.BUILTIN["dark"][k])

    def test_hidden_wins_over_any_display_rule(self):  # `label[for] { display: block }` once showed a hidden label
        css = (FIX.parent.parent / "web" / "style.css").read_text()
        self.assertRegex(css, r"(?m)^\[hidden\] \{ display: none !important; \}")


if __name__ == "__main__":
    unittest.main()
