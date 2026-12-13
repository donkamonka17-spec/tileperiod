#!/usr/bin/env python3
"""Estimate horizontal and vertical repeat period (pixels) by autocorrelation.
Usage: python3 -I tile_period.py [--threshold T] [--offset-aware] IMAGE
--offset-aware (off by default) adds a line, "vertical (offset-aware)": the row
period of brick-like textures whose rows are shifted sideways, ignoring horizontal
offsets. It runs only when a horizontal period was found.
Pure Python + Pillow. Exit 0 ok, 2 bad input."""
import sys
import argparse
from operator import mul

MAX_SIDE = 4096
WORK_SIDE = 1024   # longer sides are downscaled by an integer factor for speed
ROWS = 24          # lines sampled per axis
THRESHOLD = 0.5


def die(msg):
    print("tile_period: " + msg)
    sys.exit(2)


def autocorr_lines(lines, n):
    """Pooled normalised autocorrelation for lags 0..n//2 over equal-length lines."""
    maxlag = n // 2
    num = [0.0] * (maxlag + 1)
    den = [0.0] * (maxlag + 1)
    for ln in lines:
        m = sum(ln) / n
        x = [v - m for v in ln]
        e = sum(map(mul, x, x))
        if e < 1e-9:
            continue
        for l in range(1, maxlag + 1):
            s = sum(map(mul, x[:n - l], x[l:]))
            num[l] += s / (n - l)   # per-sample mean product
            den[l] += e / n
    return [num[l] / den[l] if den[l] > 0 else 0.0 for l in range(maxlag + 1)]


def find_peak(r, threshold):
    """Return (lag, strength) or None. Skip the central lobe, then take the
    smallest local maximum reaching 90% of the best later peak."""
    n = len(r)
    start = None
    for l in range(2, n - 1):
        if r[l] <= r[l - 1] and r[l] <= r[l + 1]:
            start = l
            break
    if start is None:
        return None
    peaks = [l for l in range(start + 1, n - 1) if r[l] >= r[l - 1] and r[l] > r[l + 1]]
    if not peaks:
        return None
    best = max(r[l] for l in peaks)
    if best < threshold:
        return None
    for l in peaks:
        if r[l] >= 0.9 * best:
            return l, r[l]
    return None


def estimate(img, threshold=THRESHOLD, offset_aware=False):
    """img: PIL 'L' image. Returns {'x': (period, strength)|None, 'y': ...}."""
    w, h = img.size
    f = max(1, -(-max(w, h) // WORK_SIDE))
    if f > 1:
        img = img.resize((max(1, w // f), max(1, h // f)))
        w, h = img.size
    px = list(img.tobytes())
    out = {}
    for axis, n, cnt in (("x", w, h), ("y", h, w)):
        k = min(ROWS, cnt)
        idx = sorted({(i * cnt) // k for i in range(k)})
        if axis == "x":
            lines = [px[i * w:(i + 1) * w] for i in idx]
        else:
            lines = [px[i::w] for i in idx]
        if n < 8:
            out[axis] = None
            continue
        pk = find_peak(autocorr_lines(lines, n), threshold)
        out[axis] = (pk[0] * f, pk[1]) if pk else None
    if offset_aware:
        xp = out["x"][0] // f if out["x"] else None
        pk = offset_vertical(img, xp, threshold)
        out["y_offset"] = (pk[0] * f, pk[1]) if pk else None
    return out, f


def offset_vertical(img, xper, threshold=THRESHOLD, harmonics=16):
    """Offset-aware vertical period for brick-like tiles (rows shifted
    horizontally against each other). Each row is folded by the horizontal
    period xper (px, in img units) and described by the magnitudes of its first
    DFT harmonics, which do not change when the row is circularly shifted.
    The vertical autocorrelation of those magnitudes gives the period.
    Returns (period, strength) in img units, or None."""
    import cmath
    w, h = img.size
    if not xper or xper < 4 or xper * 2 > w or h < 8:
        return None
    px = img.tobytes()
    K = min(harmonics, xper // 2)
    tw = [[cmath.exp(-2j * cmath.pi * k * j / xper) for j in range(xper)] for k in range(1, K + 1)]
    series = [[] for _ in range(K)]
    for y in range(h):
        fold = [0.0] * xper
        cnt = [0] * xper
        row = px[y * w:(y + 1) * w]
        for x, v in enumerate(row):
            fold[x % xper] += v
            cnt[x % xper] += 1
        fold = [a / c for a, c in zip(fold, cnt)]
        m = sum(fold) / xper
        fold = [a - m for a in fold]
        for k in range(K):
            series[k].append(abs(sum(a * t for a, t in zip(fold, tw[k]))))
    return find_peak(autocorr_lines(series, h), threshold)


def main(argv):
    ap = argparse.ArgumentParser(prog="tile_period")
    ap.add_argument("image")
    ap.add_argument("--offset-aware", action="store_true",
                    help="also report a vertical period that ignores horizontal row offsets (brick)")
    ap.add_argument("--threshold", type=float, default=THRESHOLD)
    a = ap.parse_args(argv)
    try:
        from PIL import Image
    except ImportError:
        die("Pillow is not installed")
    try:
        with Image.open(a.image) as im:
            if max(im.size) > MAX_SIDE:
                die("image is %dx%d; over %d px a side is refused" % (im.size[0], im.size[1], MAX_SIDE))
            g = im.convert("RGBA")
            bg = Image.new("RGBA", g.size, (128, 128, 128, 255))
            g = Image.alpha_composite(bg, g).convert("L")
    except SystemExit:
        raise
    except Exception as e:
        die("cannot read image: %s" % type(e).__name__)
    res, f = estimate(g, a.threshold, a.offset_aware)
    for axis, name in (("x", "horizontal"), ("y", "vertical")):
        v = res[axis]
        if v is None:
            print("%s: no clear period" % name)
        else:
            print("%s: period %d px, peak strength %.2f" % (name, v[0], v[1]))
    if a.offset_aware:
        v = res["y_offset"]
        if v is None:
            print("vertical (offset-aware): no clear period")
        else:
            print("vertical (offset-aware): period %d px, peak strength %.2f" % (v[0], v[1]))
    if f > 1:
        print("note: analysed at 1/%d scale; periods are multiples of %d" % (f, f))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
