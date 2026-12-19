"""Runs the browser-module tests in tests/web/ under Node's built-in test runner."""
import pathlib
import shutil
import subprocess
import unittest

ROOT = pathlib.Path(__file__).parent.parent
NODE = shutil.which("node")


@unittest.skipUnless(NODE, "node is not installed")
class NodeTests(unittest.TestCase):
    def test_web_modules(self):
        files = sorted(str(p) for p in (ROOT / "tests" / "web").glob("*.test.mjs"))
        self.assertTrue(files)
        r = subprocess.run([NODE, "--test", *files], capture_output=True, text=True, cwd=ROOT)
        self.assertEqual(r.returncode, 0, r.stdout[-4000:] + r.stderr[-2000:])


if __name__ == "__main__":
    unittest.main()
