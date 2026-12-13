"""cbn - color-by-number printable generator.

Two entry points:

    from cbn import make_from_image, make_from_style

    make_from_image("art.png", "out", title="My Page")
    make_from_style("orbit", "#8ecae6,#f2b8c6,#f7e2a3", "out", title="Orbit Garden")

Both write page.png (the numbered line-art page), key.png (the colored answer),
meta.json and a ready-to-print PDF.
"""
import json
import os
import re

from . import numbering, pdf, styles
from .colors import NAMED_COLORS, color_name, hex2rgb, rgbhex

__version__ = "0.1.0"
__all__ = ["make_from_image", "make_from_style", "slugify", "NAMED_COLORS", "hex2rgb", "rgbhex", "color_name"]


def slugify(text):
    s = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return s or "page"


def _finish(result, outdir, page_size, footer):
    meta = dict(result)
    meta["page_size"] = page_size
    with open(os.path.join(outdir, "meta.json"), "w") as fh:
        json.dump(meta, fh, indent=2)
    pdf_path = os.path.join(outdir, result["slug"] + ".pdf")
    pdf.compose(pdf_path, result["title"], os.path.join(outdir, "page.png"),
                result["palette"], page_size=page_size, footer=footer)
    meta["pdf"] = pdf_path
    return meta


def make_from_image(image_path, outdir, title="Untitled", slug=None, ncolors=9,
                    page_size="a4", footer="", opts=None):
    """Number an existing illustration and write a printable page."""
    slug = slug or slugify(title)
    outdir = os.path.join(outdir, slug)
    result = numbering.render(image_path, outdir, slug, title, ncolors=ncolors, opts=opts)
    return _finish(result, outdir, page_size, footer)


def make_from_style(style, palette, outdir, title="Untitled", seed=7, slug=None,
                    page_size="a4", footer="", size=1800, opts=None):
    """Draw a procedural design from a palette, then number it."""
    cols = [hex2rgb(c) if isinstance(c, str) else tuple(c) for c in palette]
    if len(cols) > 7:
        raise SystemExit("A palette of at most 7 colors keeps the key readable (got %d)." % len(cols))
    slug = slug or slugify(title)
    outdir = os.path.join(outdir, slug)
    os.makedirs(outdir, exist_ok=True)
    img = styles.draw(style, cols, seed=seed, size=size)
    src = os.path.join(outdir, "src.png")
    img.save(src)
    result = numbering.render(src, outdir, slug, title, ncolors=len(cols) + 2, opts=opts)
    return _finish(result, outdir, page_size, footer)
