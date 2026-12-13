"""Turn a flat illustration into a numbered color-by-number page.

Pipeline:
  flatten -> smooth -> quantize -> merge small color classes -> absorb specks
  -> find outlines -> place one number per colorable region

The result is a line-art page (white paper, dark outlines, one number inside
every colorable region) plus the palette that tells the reader what each number
means. See cbn.pdf for turning that into a printable PDF.
"""
import math
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from scipy import ndimage

from .colors import color_name, rgbhex

HERE = os.path.dirname(os.path.abspath(__file__))
BUNDLED_FONT = os.path.join(HERE, "data", "DejaVuSans-Bold.ttf")
FONT_CANDIDATES = [
    BUNDLED_FONT,
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/dejavu/DejaVuSans-Bold.ttf",
    "/Library/Fonts/Arial Bold.ttf",
    "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
    "C:/Windows/Fonts/arialbd.ttf",
]


def find_font(explicit=None):
    """First usable bold font: an explicit path, the bundled DejaVu, or a system font."""
    for path in ([explicit] if explicit else []) + FONT_CANDIDATES:
        if path and os.path.exists(path):
            return path
    raise SystemExit(
        "No bold font found. Pass --font /path/to/Some-Bold.ttf "
        "(the bundled cbn/data/DejaVuSans-Bold.ttf is normally present)."
    )


class Options:
    """Tuning knobs. The defaults are what the shipped example pages use."""

    def __init__(self, work=1800, median_k=5, smooth=1, min_area=0.0005,
                 small_color=0.004, ink_density=70, number_white=True,
                 font_path=None, speck_radius=14, max_specks=8):
        self.work = work                # longest side the image is scaled to
        self.median_k = median_k        # median filter radius before quantizing
        self.smooth = smooth            # extra light smoothing pass
        self.min_area = min_area        # regions smaller than this (fraction of page) are absorbed
        self.small_color = small_color  # color classes smaller than this are merged into a neighbour
        self.ink_density = ink_density  # luminance below this counts as existing line art
        self.number_white = number_white  # number enclosed white pockets as "White"
        self.font_path = font_path
        self.speck_radius = speck_radius  # regions with a smaller inscribed radius get no number
        self.max_specks = max_specks      # more tiny numbered regions than this and the page is too noisy


def _font(size, path):
    return ImageFont.truetype(path, size)


def render(image_path, outdir, slug, title, ncolors=9, opts=None):
    """Build page.png, key.png and meta data for one illustration.

    Returns a dict with the palette and a few placement statistics.
    """
    opts = opts or Options()
    os.makedirs(outdir, exist_ok=True)
    font_path = find_font(opts.font_path)

    im = Image.open(image_path).convert("RGB")
    w, h = im.size
    if max(w, h) > opts.work:
        sc = opts.work / max(w, h)
        im = im.resize((int(w * sc), int(h * sc)), Image.LANCZOS)
    im_arr = np.asarray(im).astype(np.uint8)

    pim = im
    if opts.smooth > 1:
        pim = pim.filter(ImageFilter.MedianFilter(opts.smooth))
    if opts.median_k > 1:
        pim = pim.filter(ImageFilter.MedianFilter(opts.median_k))
    a = np.asarray(pim).astype(np.uint8)
    H, W = a.shape[:2]
    total = H * W

    lum0 = 0.299 * im_arr[:, :, 0] + 0.587 * im_arr[:, :, 1] + 0.114 * im_arr[:, :, 2]

    # quantize the smoothed image, then fold near-white into paper (-1)
    qim = Image.fromarray(a).quantize(colors=ncolors + 2, method=Image.FASTOCTREE)
    pal = np.array(qim.getpalette()[: (ncolors + 2) * 3], dtype=np.float64).reshape(-1, 3)
    idx = np.asarray(qim).astype(np.int32)
    paper = pal.min(axis=1) >= 240
    pal_ids = [i for i in range(len(pal)) if not paper[i]]

    # merge color classes that cover too little of the page into the nearest big one
    counts = np.bincount(idx.ravel(), minlength=len(pal))
    keep = [i for i in pal_ids if counts[i] >= opts.small_color * total]
    if not keep:
        keep = pal_ids[:1]
    keep_arr = np.array(keep)
    remap = {}
    for i in pal_ids:
        if i in keep:
            remap[i] = i
        else:
            d = ((pal[keep_arr] - pal[i]) ** 2).sum(axis=1)
            remap[i] = keep_arr[int(d.argmin())]
    for i in range(len(pal)):
        if paper[i]:
            remap[i] = -1
    lut = np.array([remap[i] for i in range(len(pal))], dtype=np.int32)
    idx = lut[idx]

    keep_sorted = sorted(keep)
    relabel = {old: new for new, old in enumerate(keep_sorted)}
    cols = pal[keep_sorted]
    lab = np.full((H, W), -1, dtype=np.int32)
    for old, new in relabel.items():
        lab[idx == old] = new

    # absorb small islands into whatever surrounds them
    for k in range(len(keep_sorted)):
        mask = lab == k
        cc, n = ndimage.label(mask)
        if n == 0:
            continue
        sizes = np.bincount(cc.ravel())
        slices = ndimage.find_objects(cc)
        for c in range(1, n + 1):
            if sizes[c] < opts.min_area * total:
                sl = slices[c - 1]
                y0, y1 = max(sl[0].start - 4, 0), min(sl[0].stop + 4, H)
                x0, x1 = max(sl[1].start - 4, 0), min(sl[1].stop + 4, W)
                sub = cc[y0:y1, x0:x1] == c
                dil = ndimage.binary_dilation(sub, iterations=3) & ~sub
                neigh = lab[y0:y1, x0:x1][dil]
                neigh = neigh[neigh >= 0]
                lab[y0:y1, x0:x1][sub] = np.bincount(neigh).argmax() if len(neigh) else -1

    # outlines: boundaries between regions, plus dark strokes already in the art
    boundary = np.zeros((H, W), dtype=bool)
    boundary[:-1, :] |= lab[:-1, :] != lab[1:, :]
    boundary[:, :-1] |= lab[:, :-1] != lab[:, 1:]
    ink = ndimage.binary_closing(lum0 < opts.ink_density, iterations=1)
    lc, nc = ndimage.label(ink)
    if nc:
        isizes = np.bincount(lc.ravel())
        islices = ndimage.find_objects(lc)
        for c in range(1, nc + 1):
            if isizes[c] > 0.03 * total:
                sl = islices[c - 1]
                sub = lc[sl] == c
                if ndimage.distance_transform_edt(sub).max() >= 14:
                    ink[sl][sub] = False  # a solid dark fill (night sky), not an outline
    out_mask = ndimage.binary_dilation(boundary, iterations=1) | ink

    # a color that lives almost entirely inside the line art (eyes, mouths) is line art, not a color
    numbered_labels = []
    for j in range(len(keep_sorted)):
        m = lab == j
        if m.sum() > 0 and (m & out_mask).sum() / m.sum() > 0.85:
            out_mask |= m
            lab[m] = -1
        else:
            numbered_labels.append(j)

    # enclosed white pockets are colorable too: number them as White
    if opts.number_white:
        white = (lab < 0) & ~out_mask
        wc, wn = ndimage.label(white)
        if wn:
            wsizes = np.bincount(wc.ravel())
            border_ids = set(np.unique(np.r_[wc[0, :], wc[-1, :], wc[:, 0], wc[:, -1]].ravel()))
            base = len(keep_sorted)
            add = False
            for c in range(1, wn + 1):
                if c in border_ids or wsizes[c] < opts.min_area * total:
                    continue
                lab[wc == c] = base
                add = True
            if add:
                cols = np.vstack([cols, np.array([[255, 255, 255]], dtype=cols.dtype)])
                keep_sorted = list(keep_sorted) + ["white"]
                numbered_labels.append(base)

    key = np.full((H, W, 3), 255, dtype=np.uint8)
    for k in range(len(keep_sorted)):
        key[lab == k] = cols[k].astype(np.uint8)

    # draw the page and place one number per region, clear of the outlines
    page = np.full((H, W, 3), 255, dtype=np.uint8)
    page[out_mask] = (40, 40, 40)
    page_img = Image.fromarray(page)
    draw = ImageDraw.Draw(page_img)
    palette = []
    used_names = set()
    nnum = 0
    placed = 0
    specks = 0
    overlap_fixes = 0
    overlap_warn = 0

    MARGIN = 8
    # distance from each pixel to the nearest page edge: a number wants room from
    # both the outlines and the paper edge
    EDGE = np.minimum(
        np.minimum(np.arange(H)[:, None], np.arange(W)[None, :]),
        np.minimum(H - 1 - np.arange(H)[:, None], W - 1 - np.arange(W)[None, :]),
    )

    def ink_frac(x0, y0, x1, y1):
        x0, y0 = max(0, x0), max(0, y0)
        x1, y1 = min(W, x1), min(H, y1)
        if x1 <= x0 or y1 <= y0:
            return 1.0
        return float(out_mask[y0:y1, x0:x1].mean())

    for k in numbered_labels:
        mask = lab == k
        if mask.sum() < opts.min_area * total:
            continue
        nnum += 1
        c = cols[k]
        if tuple(int(x) for x in c) == (255, 255, 255):
            nm = "White" if "White" not in used_names else color_name((250, 250, 240), used_names)
        else:
            nm = color_name(c, used_names)
        used_names.add(nm)
        palette.append({"n": nnum, "name": nm, "hex": rgbhex(c)})

        cc, nc = ndimage.label(mask)
        sizes = np.bincount(cc.ravel())
        slices = ndimage.find_objects(cc)
        for comp in range(1, nc + 1):
            if sizes[comp] < opts.min_area * total:
                continue
            r = math.sqrt(sizes[comp] / math.pi)
            if r < 6:
                continue
            if r < opts.speck_radius:
                specks += 1
            sl = slices[comp - 1]
            sub = cc[sl] == comp
            # pad first: a region that touches its own bounding box would otherwise
            # look "deep" at the edge, because nothing outside the box counts as outside
            dreg = ndimage.distance_transform_edt(np.pad(sub, 2))[2:-2, 2:-2]

            # candidate spots: deepest interior points first (farthest from the
            # outlines), then a coarse grid so shapes touching the page edge still
            # get a spot that leaves room for the digits
            deff = np.minimum(dreg, EDGE[sl])
            ys, xs = np.nonzero(sub)
            dflat = deff[ys, xs]
            k = min(400, dflat.size)
            top = np.argpartition(-dflat, k - 1)[:k]
            order = top[np.argsort(-dflat[top])]
            cands = []
            seen = set()
            for i in order:
                cell = (int(ys[i]) // 6, int(xs[i]) // 6)
                if cell in seen:
                    continue
                seen.add(cell)
                cands.append((int(ys[i]), int(xs[i])))
                if len(cands) >= 60:
                    break
            step = max(10, int(max(sub.shape) / 80))
            grid = np.argwhere(sub[::step, ::step])
            gvals = deff[::step, ::step][grid[:, 0], grid[:, 1]] if grid.size else np.array([])
            if grid.size:
                gorder = np.argsort(-gvals)[:200]
                for i in gorder:
                    pt = (int(grid[i][0]) * step, int(grid[i][1]) * step)
                    if pt not in cands:
                        cands.append(pt)

            ok = False
            best_all = None
            for frac in (0.9, 0.7, 0.55, 0.45):
                fs = int(min(max(r * frac, 11), 64))
                f = _font(fs, font_path)
                tb = draw.textbbox((0, 0), str(nnum), font=f)
                tw, th = tb[2] - tb[0], tb[3] - tb[1]
                for py, px in cands:
                    cy, cx = sl[0].start + py, sl[1].start + px
                    x0 = int(cx - tw / 2 - tb[0])
                    y0 = int(cy - th / 2 - tb[1])
                    x1, y1 = x0 + tw, y0 + th
                    if x0 < MARGIN or y0 < MARGIN or x1 > W - MARGIN or y1 > H - MARGIN:
                        continue  # a number clipped by the page edge is not readable
                    # the number has to sit inside its own region, not across an outline
                    sy0 = max(y0 - sl[0].start, 0)
                    sy1 = min(y1 - sl[0].start, sub.shape[0])
                    sx0 = max(x0 - sl[1].start, 0)
                    sx1 = min(x1 - sl[1].start, sub.shape[1])
                    if sy1 <= sy0 or sx1 <= sx0:
                        continue
                    room = 1.6 * dreg[py, px] + 2
                    if th > room or tw > room:
                        continue  # digits wider or taller than the space in the region
                    box = (y1 - y0) * (x1 - x0)
                    if sub[sy0:sy1, sx0:sx1].sum() < 0.9 * box:
                        continue
                    fr = ink_frac(x0, y0, x1, y1)
                    if best_all is None or fr < best_all[0]:
                        best_all = (fr, x0, y0, f)
                    if fr > 0.06:
                        continue
                    draw.text((x0, y0), str(nnum), font=f, fill=(40, 40, 40))
                    placed += 1
                    ok = True
                    if frac < 0.9:
                        overlap_fixes += 1
                    break
                if ok:
                    break

            if not ok:
                # thin spikes and slivers: accept a smaller number that still fits
                # inside the region, and count it as a tight fit
                for fs in (12, 10, 9):
                    f = _font(fs, font_path)
                    tb = draw.textbbox((0, 0), str(nnum), font=f)
                    tw, th = tb[2] - tb[0], tb[3] - tb[1]
                    for py, px in cands:
                        cy, cx = sl[0].start + py, sl[1].start + px
                        x0 = int(cx - tw / 2 - tb[0])
                        y0 = int(cy - th / 2 - tb[1])
                        x1, y1 = x0 + tw, y0 + th
                        if x0 < MARGIN or y0 < MARGIN or x1 > W - MARGIN or y1 > H - MARGIN:
                            continue
                        sy0 = max(y0 - sl[0].start, 0)
                        sy1 = min(y1 - sl[0].start, sub.shape[0])
                        sx0 = max(x0 - sl[1].start, 0)
                        sx1 = min(x1 - sl[1].start, sub.shape[1])
                        if sy1 <= sy0 or sx1 <= sx0:
                            continue
                        box = (y1 - y0) * (x1 - x0)
                        if sub[sy0:sy1, sx0:sx1].sum() < 0.75 * box:
                            continue
                        if ink_frac(x0, y0, x1, y1) > 0.12:
                            continue
                        draw.text((x0, y0), str(nnum), font=f, fill=(40, 40, 40))
                        placed += 1
                        overlap_warn += 1
                        ok = True
                        break
                    if ok:
                        break

            if not ok:
                if best_all is None or sizes[comp] > 0.005 * total:
                    raise SystemExit(
                        "FAIL %s: a region is too thin for a readable number "
                        "(no spot keeps the digits inside the region). Use a flatter, "
                        "bolder illustration or fewer colors." % slug
                    )
                fr, x0, y0, f = best_all
                draw.text((x0, y0), str(nnum), font=f, fill=(40, 40, 40))
                placed += 1
                overlap_warn += 1

    if placed == 0:
        raise SystemExit("FAIL %s: no numbers could be placed - the image has no colorable regions." % slug)
    if specks > opts.max_specks:
        raise SystemExit(
            "FAIL %s: %d tiny numbered regions - the page is too noisy. Use a flatter, bolder "
            "illustration or fewer colors." % (slug, specks)
        )

    page_img.save(os.path.join(outdir, "page.png"))
    Image.fromarray(key).save(os.path.join(outdir, "key.png"))
    return {
        "slug": slug,
        "title": title,
        "palette": palette,
        "numbers": placed,
        "specks": specks,
        "overlap_fixes": overlap_fixes,
        "overlap_warns": overlap_warn,
    }
