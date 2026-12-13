# tile_period

Estimates a texture's horizontal and vertical repeat period in pixels by autocorrelation.
One file, `tile_period.py`; Python 3 and Pillow, no numpy. MIT licence.

## Install

    python3 -m pip install Pillow
    # then copy tile_period.py anywhere; there is nothing else to install

## Usage

    python3 -I tile_period.py [--threshold 0.5] [--offset-aware] IMAGE

Prints `period N px, peak strength S` per axis, or `no clear period` when the best peak is under the
threshold (default 0.5). Exit 0 on a result, 2 on bad input (unreadable file, or more than 4096 px a side).

`--offset-aware` (off by default; the default output is unchanged) adds one line, `vertical (offset-aware)`,
for brick-like textures whose rows are shifted sideways against each other. See below.

## Examples

Make three synthetic 512 px images (a clean 64 px tile repeat, a brick with random row offsets, white
noise), then measure them (output below is from a real run):

    python3 gen_fixtures.py ex

    $ python3 -I tile_period.py ex/clean.png
    horizontal: period 64 px, peak strength 1.00
    vertical: period 64 px, peak strength 1.00

    $ python3 -I tile_period.py ex/none.png
    horizontal: no clear period
    vertical: no clear period

    $ python3 -I tile_period.py --offset-aware ex/brick.png
    horizontal: period 64 px, peak strength 1.00
    vertical: no clear period
    vertical (offset-aware): period 32 px, peak strength 1.00

Without the flag the brick image gives the first two lines only: the vertical blind spot is real.
A missing file prints `tile_period: cannot read image: FileNotFoundError` and exits 2.

## The brick case

Vertical autocorrelation runs down columns. When each row of bricks is shifted by an offset that does not
cycle, columns do not repeat, so plain vertical finds nothing. With `--offset-aware` each row is folded by
the horizontal period and described by the magnitudes of its first 16 DFT harmonics (unchanged when the
row is circularly shifted); the usual vertical autocorrelation then runs on those. The number reported is
the brick **row** period, ignoring horizontal offsets. For a brick whose offsets alternate regularly, plain
vertical reports the full repeat (two rows) and the flagged line reports one row; both are right for
different questions. It runs only when a horizontal period was found.

## Limits (measured; synthetic images plus a few crops of real photos)

- Samples 24 rows/columns and searches lags up to half the side: a period over half the image is not seen.
- Images over 1024 px are downscaled by an integer factor first, so periods are multiples of that factor
  (a note says so). A 2000x1500 image with a true period of 101 reported 202.
- Picks the smallest strong peak, so a tile of two near-identical halves may report the half.
- Fine, smooth or low-contrast textures give weak peaks; the 0.5 threshold is untuned. A low-contrast crop
  (asphalt) lost its period under Gaussian noise of sigma 10 (one texture, cause not isolated).
- No sub-pixel periods, no rotated lattices; alpha is composited on grey.
- A 1024 px photograph (not a tile) gave `vertical: period 4 px, peak strength 0.57` in a cold trial, a false
  period just over the 0.5 threshold: treat peaks under about 0.7 as weak, and look at the image.
- Real photos: 12 untiled textures, 11 gave no period (expected, they are not repeats), 1 fine woven cloth
  gave 11 to 12 px (plausible thread pitch, checked by eye only). Made repeats of four real crops (200 px
  patch tiled to 1024): exact copies, brightness jitter of 8 and noise sigma 10 gave the right period on
  22 of 24 axis results; the 2 misses were the one low-contrast crop under noise.
- Brick (the same four crops with random row offsets): horizontal right 4 of 4; plain vertical 0 of 4
  (3 none, 1 the cloth's own weave); `--offset-aware` 200 (the truth) on 4 of 4.
- `--offset-aware` extra limits: needs a horizontal period first; reports row height, not the offset, and
  does not say the pattern is brick-like; offsets along x only. Magnitudes drop phase between harmonics,
  so textures that are mirror or phase variants of each other could read as equal (not tested).
- Noisy brick (64x32 brick, sigma 5, 15, 30, five seeds each): 15 of 15 runs gave 64 and 32, no false period.
  Not tried above sigma 30. A brick cell of 127x64 shrunk to 63.5 reported 127 (a whole multiple), never 63.5;
  a non-integer row height was not tested.
- Time on a 1024 px brick, pure Python: about 0.58 s plain, 1.0 s with `--offset-aware`.
- Not tested: rotated bricks, column offsets, jitter on brick.

## Tests

    python3 -m unittest discover -s tests

11 tests, using three small generated fixtures (`gen_fixtures.py`): a clean tile, an offset brick, noise.
