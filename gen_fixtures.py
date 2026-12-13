"""Make three small synthetic fixtures. Usage: python3 gen_fixtures.py OUTDIR

clean.png   64x64 random cell repeated 8x8 (512 px); period 64 both ways.
brick.png   64x32 random brick, 16 rows, each row shifted by a random offset (512 px).
none.png    512 px white noise (not a tiling).
Deterministic (fixed seeds)."""
import os
import random
import sys

from PIL import Image


def cell(r, w, h):
    return Image.frombytes("L", (w, h), bytes(r.randrange(256) for _ in range(w * h)))


def clean(size=512, cw=64, ch=64, seed=7):
    c = cell(random.Random(seed), cw, ch)
    im = Image.new("L", (size, size))
    for x in range(0, size, cw):
        for y in range(0, size, ch):
            im.paste(c, (x, y))
    return im


def brick(size=512, bw=64, bh=32, seed=5):
    r = random.Random(seed)
    c = cell(r, bw, bh)
    rows = range(0, size, bh)
    shifts = [r.randrange(bw) for _ in rows]
    im = Image.new("L", (size, size))
    for i, y in enumerate(rows):
        for x in range(-shifts[i], size, bw):
            im.paste(c, (x, y))
    return im


def none(size=512, seed=9):
    return cell(random.Random(seed), size, size)


def main(argv):
    if len(argv) != 1:
        print("usage: python3 gen_fixtures.py OUTDIR")
        return 2
    os.makedirs(argv[0], exist_ok=True)
    for name, f in (("clean", clean), ("brick", brick), ("none", none)):
        f().save(os.path.join(argv[0], name + ".png"))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
