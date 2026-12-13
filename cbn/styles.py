"""Procedural radial designs, drawn as flat filled shapes.

Each style paints flat color regions with no gradients, which is exactly what
the numbering step wants: every region becomes one number. Add a style by
writing a branch in `draw()` that fills regions and returns the image.
"""
import math
import random

from PIL import Image, ImageDraw

STYLES = ("sunburst", "orbit", "crystal", "pinwheel", "petals", "medallion")


def hex2rgb(h):
    h = h.strip().lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def _ring_angles(n, offset=0.0):
    return [offset + 2 * math.pi * i / n for i in range(n)]


def draw(style, colors, seed=7, size=1800):
    """Return a PIL image of `style` using `colors` (list of RGB tuples)."""
    if style not in STYLES:
        raise SystemExit("unknown style %r - choose from %s" % (style, ", ".join(STYLES)))
    random.seed(seed)
    C = size // 2
    R = C - 60
    ncol = len(colors)

    def polar(a, r):
        return (C + r * math.cos(a), C + r * math.sin(a))

    def pick(i):
        return colors[i % ncol]

    def shape_pts(kind, a, r, w, h):
        cx, cy = polar(a, r)
        ca, sa = math.cos(a), math.sin(a)

        def rot(px, py):
            return (cx + px * ca - py * sa, cy + px * sa + py * ca)

        if kind == "kite":
            return [rot(0, -h), rot(w, 0), rot(0, h), rot(-w, 0)]
        if kind == "diamond":
            return [rot(0, -h), rot(w * 0.6, 0), rot(0, h), rot(-w * 0.6, 0)]
        return None

    def petal_pts(a, r, w, h):
        cx, cy = polar(a, r)
        ca, sa = math.cos(a), math.sin(a)
        pts = []
        steps = 28
        for i in range(steps):
            t = 2 * math.pi * i / steps
            ex, ey = math.cos(t), math.sin(t)
            taper = 0.45 + 0.55 * (0.5 - 0.5 * ex)  # narrow at the inner end
            px, py = ex * h * 0.5, ey * w * taper
            pts.append((cx + px * ca - py * sa, cy + px * sa + py * ca))
        return pts

    img = Image.new("RGB", (size, size), (255, 255, 255))
    d = ImageDraw.Draw(img)

    if style == "sunburst":
        d.ellipse([C - R * 0.28, C - R * 0.28, C + R * 0.28, C + R * 0.28], fill=pick(0))
        d.ellipse([C - R * 0.16, C - R * 0.16, C + R * 0.16, C + R * 0.16], fill=pick(1))
        n = random.choice([18, 20, 22, 24, 26, 28])
        for i, a in enumerate(_ring_angles(n)):
            w = R * 0.09
            p1 = polar(a - w / R * 2.2, R * 0.30)
            p2 = polar(a + w / R * 2.2, R * 0.30)
            tip = polar(a, R if i % 2 == 0 else R * 0.78)
            d.polygon([p1, p2, tip], fill=pick(2 + i % (ncol - 2) if ncol > 2 else i))
        for i, a in enumerate(_ring_angles(n, math.pi / n)):
            x, y = polar(a, R * 0.55)
            rr = R * 0.045
            d.ellipse([x - rr, y - rr, x + rr, y + rr], fill=pick(i + 1))

    elif style == "orbit":
        d.ellipse([C - R * 0.14, C - R * 0.14, C + R * 0.14, C + R * 0.14], fill=pick(0))
        rings = [(0.28, random.choice([7, 8, 9]), 0.105),
                 (0.52, random.choice([10, 12, 13]), 0.095),
                 (0.76, random.choice([13, 15, 16]), 0.085),
                 (0.97, random.choice([17, 19, 20]), 0.07)]
        for ri, (rf, n, sr) in enumerate(rings):
            for i, a in enumerate(_ring_angles(n, ri * 0.17)):
                x, y = polar(a, R * rf)
                rr = R * sr
                d.ellipse([x - rr, y - rr, x + rr, y + rr], fill=pick(ri + i))
                rr2 = rr * 0.4
                d.ellipse([x - rr2, y - rr2, x + rr2, y + rr2], fill=(255, 255, 255))

    elif style == "crystal":
        d.polygon([(C, C - R * 0.16), (C + R * 0.16, C), (C, C + R * 0.16), (C - R * 0.16, C)], fill=pick(0))
        for ring_i, (rf, n, w, h) in enumerate([
                (random.uniform(0.32, 0.40), random.choice([6, 8, 10]), 60, 130),
                (random.uniform(0.58, 0.66), random.choice([12, 14, 16, 18]), 52, 120),
                (random.uniform(0.84, 0.92), random.choice([20, 22, 24, 26]), 44, 105)]):
            for i, a in enumerate(_ring_angles(n, ring_i * 0.13)):
                d.polygon(shape_pts("diamond", a, R * rf, w, h), fill=pick(ring_i + i))

    elif style == "pinwheel":
        n = random.choice([8, 10, 12, 14, 16])
        d.ellipse([C - R * 0.12, C - R * 0.12, C + R * 0.12, C + R * 0.12], fill=pick(0))
        for i, a in enumerate(_ring_angles(n)):
            p0 = polar(a, R * 0.14)
            p1 = polar(a + math.pi / n, R * 0.62)
            p2 = polar(a, R * 0.95)
            p3 = polar(a - math.pi / n * 0.4, R * 0.5)
            d.polygon([p0, p1, p2, p3], fill=pick(i))
        for i, a in enumerate(_ring_angles(n, math.pi / n)):
            x, y = polar(a, R * 0.72)
            rr = R * 0.05
            d.ellipse([x - rr, y - rr, x + rr, y + rr], fill=pick(i + 2))

    elif style == "petals":
        d.ellipse([C - R * 0.10, C - R * 0.10, C + R * 0.10, C + R * 0.10], fill=pick(0))
        for ring_i, (rf, n, w, h) in enumerate([
                (random.uniform(0.22, 0.30), random.choice([6, 8, 10]), 70, 200),
                (random.uniform(0.48, 0.56), random.choice([10, 12, 14, 16]), 62, 190),
                (random.uniform(0.76, 0.84), random.choice([18, 20, 24]), 52, 175)]):
            for i, a in enumerate(_ring_angles(n, ring_i * 0.11)):
                d.polygon(petal_pts(a, R * rf, w, h), fill=pick(ring_i + i))

    elif style == "medallion":
        for ring_i, (rf, rw) in enumerate([
                (random.uniform(0.94, 0.98), 0.05), (random.uniform(0.74, 0.82), 0.06),
                (random.uniform(0.54, 0.62), 0.05), (random.uniform(0.32, 0.40), 0.06)]):
            r0, r1 = R * (rf - rw), R * (rf + rw)
            d.ellipse([C - r1, C - r1, C + r1, C + r1], fill=pick(ring_i))
            d.ellipse([C - r0, C - r0, C + r0, C + r0], fill=(255, 255, 255))
        d.ellipse([C - R * 0.18, C - R * 0.18, C + R * 0.18, C + R * 0.18], fill=pick(ncol - 1))
        for ring_i, (rf, n, w, h) in enumerate([
                (0.69, random.choice([8, 10, 12, 14]), 46, 90),
                (0.47, random.choice([6, 8, 10]), 40, 80)]):
            for i, a in enumerate(_ring_angles(n)):
                d.polygon(shape_pts("diamond", a, R * rf, w, h), fill=pick(i + ring_i + 1))

    return img
