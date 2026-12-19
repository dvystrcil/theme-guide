"""VS Code theme -> theme-guide roles. Expected values are worked by hand from docs/roles.md."""
import pathlib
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


if __name__ == "__main__":
    unittest.main()
