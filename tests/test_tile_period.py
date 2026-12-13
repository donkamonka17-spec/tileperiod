import os
import random
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
TOOL = os.path.join(ROOT, "tile_period.py")
sys.path.insert(0, ROOT)
import gen_fixtures as gf  # noqa: E402
from PIL import Image  # noqa: E402


def run(*args):
    p = subprocess.run([sys.executable, "-I", TOOL, *args], capture_output=True, text=True)
    return p.returncode, p.stdout


def period(out, name):
    for ln in out.splitlines():
        if ln.startswith(name):
            return None if "no clear" in ln else int(ln.split("period ")[1].split()[0])
    return "missing"


class T(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.d = cls.tmp.name
        for name, f in (("clean", gf.clean), ("brick", gf.brick), ("none", gf.none)):
            f().save(os.path.join(cls.d, name + ".png"))

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def p(self, n):
        return os.path.join(self.d, n)

    def test_clean_tile(self):
        rc, o = run(self.p("clean.png"))
        self.assertEqual(rc, 0)
        self.assertEqual((period(o, "horizontal"), period(o, "vertical")), (64, 64), o)

    def test_non_square_cell(self):
        gf.clean(512, 64, 100).save(self.p("c64_100.png"))
        rc, o = run(self.p("c64_100.png"))
        self.assertEqual((period(o, "horizontal"), period(o, "vertical")), (64, 100), o)

    def test_noisy_clean_tile(self):
        r = random.Random(1)
        im = gf.clean()
        im = Image.frombytes("L", im.size, bytes(min(255, max(0, v + r.randrange(-30, 31)))
                                                  for v in im.tobytes()))
        im.save(self.p("noisy.png"))
        rc, o = run(self.p("noisy.png"))
        self.assertEqual((period(o, "horizontal"), period(o, "vertical")), (64, 64), o)

    def test_non_tiling(self):
        rc, o = run(self.p("none.png"))
        self.assertEqual(rc, 0)
        self.assertEqual((period(o, "horizontal"), period(o, "vertical")), (None, None), o)

    def test_flat(self):
        Image.new("L", (128, 128), 90).save(self.p("flat.png"))
        rc, o = run(self.p("flat.png"))
        self.assertEqual(rc, 0)
        self.assertIn("no clear period", o)

    def test_errors(self):
        with open(self.p("bad.png"), "wb") as fh:
            fh.write(b"not an image")
        rc, o = run(self.p("bad.png"))
        self.assertEqual(rc, 2)
        self.assertNotIn("Traceback", o)
        self.assertIn("cannot read", o)
        rc, o = run(self.p("missing.png"))
        self.assertEqual(rc, 2)
        Image.new("L", (4097, 8)).save(self.p("big.png"))
        rc, o = run(self.p("big.png"))
        self.assertEqual(rc, 2)
        self.assertIn("refused", o)
        self.assertEqual(run()[0], 2)

    def test_brick_default_misses_vertical(self):
        rc, o = run(self.p("brick.png"))
        self.assertEqual((period(o, "horizontal"), period(o, "vertical")), (64, None), o)
        self.assertNotIn("offset-aware", o)

    def test_brick_offset_aware(self):
        rc, o = run("--offset-aware", self.p("brick.png"))
        self.assertEqual(period(o, "horizontal"), 64, o)
        self.assertEqual(period(o, "vertical (offset-aware)"), 32, o)

    def test_brick_60x30(self):
        gf.brick(600, 60, 30, seed=3).save(self.p("b60.png"))
        rc, o = run("--offset-aware", self.p("b60.png"))
        self.assertEqual(period(o, "vertical (offset-aware)"), 30, o)

    def test_noisy_brick(self):
        r = random.Random(3)
        im = gf.brick()
        im = Image.frombytes("L", im.size, bytes(min(255, max(0, round(v + r.gauss(0, 15))))
                                                  for v in im.tobytes()))
        im.save(self.p("bn.png"))
        rc, o = run("--offset-aware", self.p("bn.png"))
        self.assertEqual(period(o, "horizontal"), 64, o)
        self.assertEqual(period(o, "vertical (offset-aware)"), 32, o)

    def test_flag_is_additive(self):
        for n in ("clean.png", "none.png"):
            _, o0 = run(self.p(n))
            _, o1 = run("--offset-aware", self.p(n))
            self.assertTrue(o1.startswith(o0), o1)
        _, o1 = run("--offset-aware", self.p("clean.png"))
        self.assertEqual(period(o1, "vertical (offset-aware)"), 64, o1)
        _, o1 = run("--offset-aware", self.p("none.png"))
        self.assertIsNone(period(o1, "vertical (offset-aware)"))


if __name__ == "__main__":
    unittest.main()
