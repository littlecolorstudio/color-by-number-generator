# Color-by-Number Printable Generator

Turn a flat illustration, or a procedural pattern, into a printable color-by-number page: numbered line art, a matching color key, and a print-ready PDF.

![A generated color-by-number page](examples/output/sunny-house/page.png)

This is the tool behind the pages on [Little Color Studio](https://littlecolorstudio.pages.dev). It is small, has no AI or network calls, and runs on a laptop.

## What it does

Given flat art (no gradients, few colors), it:

1. smooths and quantizes the image to the number of colors you ask for,
2. merges color classes that are too small to color,
3. finds the outlines between regions,
4. draws one number inside every colorable region, sized and placed so it does not sit on a line,
5. writes a color key (`1 Terracotta`, `2 Sage`, ...) and a PDF with the title, the page and the key.

You get a page a person can color with a printed key, without any manual tracing.

## Install

Python 3.10+ and four libraries:

```bash
git clone https://github.com/littlecolorstudio/color-by-number-generator.git
cd color-by-number-generator
pip install -r requirements.txt
```

## Quick start (one command, one file)

```bash
python -m cbn style petals --palette "#cdb4db,#f2b8c6,#f7e2a3,#a7c957,#8ecae6,#ffb4a2" --title "Petal Crown" -o out
```

That writes `out/petal-crown/page.png`, `out/petal-crown/key.png` and `out/petal-crown/petal-crown.pdf`.

## Use your own art

```bash
python -m cbn image my-illustration.png --title "My Page" --colors 9 -o out
```

`--colors` is how many color classes to aim for. Fewer colors means bigger, easier regions; more colors means more detail. 6 to 10 works well for adult pages, 4 to 6 for children.

Tips for art that numbers cleanly: flat fills, no gradients or shadows, no thin strokes, and each shape big enough to hold a digit. A photo, a pencil sketch, or a detailed scene with hundreds of tiny parts will produce a cramped page, and the tool will tell you so instead of shipping it.

## Procedural styles

Six built-in patterns, drawn from your palette (up to 7 colors):

```bash
python -m cbn styles                     # sunburst orbit crystal pinwheel petals medallion
python -m cbn style sunburst --palette "#f6c453,#e8875b,#d95f4b,#7fb3a3,#f2e3c6,#a8c8e8" --title "Sunrise Burst" --seed 21 -o out
```

`--seed` changes the ring counts and offsets, so one style gives you many different designs.

Wide shapes number best. `petals`, `sunburst`, `crystal` and `pinwheel` leave big regions. `orbit` and `medallion` use thin bands, so their numbers come out small; raise the circle radius in `cbn/styles.py` if you want them bolder.

## Examples

All three were made by the commands above; the PDFs are in `examples/output/`.

| Sunny House (image mode) | Petal Crown (petals) | Sunrise Burst (sunburst) |
| --- | --- | --- |
| ![Sunny House](examples/output/sunny-house/page.png) | ![Petal Crown](examples/output/petal-crown/page.png) | ![Sunrise Burst](examples/output/sunrise-burst/page.png) |

The colored answers are next to them as `key.png`, for example `examples/output/sunny-house/key.png`:

![Color key render](examples/output/sunny-house/key.png)

## Output

```
out/<slug>/
  src.png        the flat art that was numbered (for style runs)
  page.png       numbered line art, white paper
  key.png        the same page filled with the palette
  meta.json      palette, number count, fit statistics
  <slug>.pdf     printable page: title, art, color key
```

## Options

| Flag | Default | Meaning |
| --- | --- | --- |
| `-o, --out` | `out` | output folder |
| `--slug` | from the title | output subfolder name |
| `--page-size` | `a4` | `a4` or `letter` |
| `--footer` | empty | small line under the title |
| `--font` | bundled DejaVu Sans Bold | font for the numbers |
| `--colors` | `9` | color classes to aim for (image mode) |
| `--palette` | required | hex colors, max 7 (style mode) |
| `--seed` | `7` | pattern variation (style mode) |
| `--size` | `1800` | canvas size in pixels (style mode) |

Finer tuning lives in `cbn.numbering.Options`: minimum region size, ink threshold, whether enclosed white areas get a number, and how many tiny numbered regions are tolerated before the page is refused.

## How it works

`cbn/numbering.py` is the whole trick. The image is median-filtered and quantized (Pillow's octree), small color classes are folded into their nearest neighbor, and small islands are absorbed. Region boundaries plus any existing dark strokes become the outline mask. Then, for each connected region, the code searches for a spot where a digit fits inside the region and clear of the outlines, trying a smaller font before giving up. `cbn/pdf.py` lays the page and the key onto A4 or US Letter.

It refuses a page (non-zero exit) when the result would be unreadable: no numbers placed at all, more than eight regions too small to hold a number, or a large region with no spot for a digit. That guard is deliberate; a page with unreadable numbers is worse than no page.

## Tests

```bash
python tests/test_smoke.py
```

Draws a small scene, numbers it, and checks that a PDF with real content comes out.

## License

MIT. The bundled DejaVu Sans Bold font keeps its own license (see `cbn/data/FONT-LICENSE.txt`).

Pages you generate are yours. Please do not use the tool to reproduce artwork you do not have the rights to.
