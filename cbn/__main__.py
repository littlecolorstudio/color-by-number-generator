"""Command line: python -m cbn style|image ... -o OUTDIR"""
import argparse
import os
import sys

from . import __version__, make_from_image, make_from_style, styles


def main(argv=None):
    p = argparse.ArgumentParser(
        prog="cbn",
        description="Turn flat art, or a procedural pattern, into a printable color-by-number page (PDF).",
    )
    p.add_argument("--version", action="version", version="cbn " + __version__)
    sub = p.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("style", help="draw a procedural design and number it")
    s.add_argument("style", choices=list(styles.STYLES))
    s.add_argument("--palette", required=True, help='comma-separated hex colors, e.g. "#f6c453,#e8875b,#d95f4b"')
    s.add_argument("--title", default="Color by number page")
    s.add_argument("--seed", type=int, default=7)
    s.add_argument("--size", type=int, default=1800, help="canvas size in pixels (default 1800)")

    i = sub.add_parser("image", help="number an existing illustration")
    i.add_argument("input", help="path to a flat illustration (png/jpg)")
    i.add_argument("--title", default="Color by number page")
    i.add_argument("--colors", type=int, default=9, help="how many color classes to aim for (default 9)")

    for q in (s, i):
        q.add_argument("-o", "--out", default="out", help="output folder (default ./out)")
        q.add_argument("--slug", default=None, help="output subfolder name (default: from the title)")
        q.add_argument("--page-size", default="a4", choices=["a4", "letter"])
        q.add_argument("--footer", default="", help="small line under the title (default: none)")
        q.add_argument("--font", default=None, help="path to a bold TTF for the numbers")

    sub.add_parser("styles", help="list the built-in procedural styles")
    a = p.parse_args(argv)

    if a.cmd == "styles":
        print("\n".join(styles.STYLES))
        return 0

    from .numbering import Options

    opts = Options(font_path=a.font)
    if a.cmd == "style":
        meta = make_from_style(a.style, a.palette.split(","), a.out, title=a.title,
                               seed=a.seed, slug=a.slug, page_size=a.page_size,
                               footer=a.footer, size=a.size, opts=opts)
    else:
        meta = make_from_image(a.input, a.out, title=a.title, slug=a.slug,
                               ncolors=a.colors, page_size=a.page_size,
                               footer=a.footer, opts=opts)

    print("page:    %s" % os.path.join(a.out, meta["slug"], "page.png"))
    print("key:     %s" % os.path.join(a.out, meta["slug"], "key.png"))
    print("pdf:     %s" % meta["pdf"])
    print("numbers: %d placed, %d colors in the key" % (meta["numbers"], len(meta["palette"])))
    return 0


if __name__ == "__main__":
    sys.exit(main())
