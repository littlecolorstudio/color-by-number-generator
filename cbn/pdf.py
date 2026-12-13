"""Compose a printable page: title, numbered art, color key, small footer."""
import os

from reportlab.lib.pagesizes import A4, LETTER
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas

from .colors import hex2rgb

PAGE_SIZES = {"a4": A4, "letter": LETTER}


def compose(pdf_path, title, page_png, palette, page_size="a4", footer=""):
    pw, ph = PAGE_SIZES[page_size.lower()]
    c = canvas.Canvas(pdf_path, pagesize=(pw, ph))
    c.setFont("Helvetica-Bold", 20)
    c.drawCentredString(pw / 2, ph - 50, title)
    if footer:
        c.setFont("Helvetica", 10)
        c.drawCentredString(pw / 2, ph - 68, footer)

    img = ImageReader(page_png)
    iw, ih = img.getSize()
    avail_w, avail_h = pw - 80, ph - 220
    sc = min(avail_w / iw, avail_h / ih)
    dw, dh = iw * sc, ih * sc
    c.drawImage(page_png, (pw - dw) / 2, 130 + (avail_h - dh) / 2, width=dw, height=dh)

    y = 100
    c.setFont("Helvetica-Bold", 11)
    c.drawString(40, y, "Color key")
    y -= 16
    x = 40
    c.setFont("Helvetica", 9)
    for p in palette:
        r, g, b = hex2rgb(p["hex"])
        c.setFillColorRGB(r / 255, g / 255, b / 255)
        c.rect(x, y, 10, 10, fill=1, stroke=0)
        c.setFillColorRGB(0.1, 0.1, 0.1)
        c.drawString(x + 14, y + 2, "%d %s" % (p["n"], p["name"]))
        x += 110
        if x > pw - 110:
            x = 40
            y -= 14
    c.showPage()
    c.save()
    return pdf_path
