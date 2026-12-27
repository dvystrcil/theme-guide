"""The browser modules (web/roles.js, web/fluidd.js, web/orca.js) must give byte-identical results to the
Python ones for every fixture, so the page and the CLI can never drift apart."""
import json
import pathlib
import shutil
import subprocess
import sys
import tempfile
import unittest

from themeguide import roles
from themeguide.targets import fluidd, orca

ROOT = pathlib.Path(__file__).parent.parent
sys.path.insert(0, str(ROOT / "tests"))
import test_roles  # noqa: E402  (the colour-blindness simulation lives there)

FIX = ROOT / "tests" / "fixtures"
NODE = shutil.which("node")

EXISTING = ".v-card { border-radius: 1em; }\n.x { content: \"" + fluidd.START + "\"; }\n\n" + fluidd.START + "\n/* old block */\n" + fluidd.END + "\n/* after */\n"


@unittest.skipUnless(NODE, "node is not installed")
class Parity(unittest.TestCase):
    def js(self, fixture, existing=None):
        args = [NODE, str(ROOT / "tests" / "parity.mjs"), str(fixture)] + ([str(existing)] if existing else [])
        return json.loads(subprocess.run(args, check=True, capture_output=True, text=True).stdout)

    def test_every_fixture(self):
        fixtures = sorted(FIX.glob("*.json*"))
        self.assertGreaterEqual(len(fixtures), 4)
        with tempfile.TemporaryDirectory() as d:
            css = pathlib.Path(d) / "custom.css"
            css.write_text(EXISTING)
            for f in fixtures:
                with self.subTest(fixture=f.name):
                    py = roles.vscode_to_roles(roles.load_theme(f.read_text()))
                    js = self.js(f, css)
                    self.assertEqual(js["theme"], py)
                    self.assertEqual(js["css"], fluidd.render(py))
                    self.assertEqual(js["cssLayout"], fluidd.render(py, layout=True))
                    self.assertEqual(js["orca"], orca.dumps(py))
                    self.assertEqual(js["minDistance"], test_roles.MIN_DISTANCE)
                    self.assertEqual(len(js["distances"]), 18)  # 6 pairs x 3 kinds
                    for a, b, kind, d in js["distances"]:
                        self.assertAlmostEqual(
                            d, test_roles.simulated_distance(py["roles"][a], py["roles"][b], kind), places=6)
                    self.assertEqual(js["applied"], fluidd.apply(EXISTING, fluidd.render(py, layout=True)))


if __name__ == "__main__":
    unittest.main()
