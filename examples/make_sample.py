"""Draw the flat sample illustration used to demo `cbn image`.

Everything here is drawn from scratch with Pillow: no third-party art.
Run:  python examples/make_sample.py examples/sample-illustration.png
"""
import sys

from PIL import Image, ImageDraw

W = H = 1400


def main(path):
    img = Image.new("RGB", (W, H), "#a7d3f0")  # sky
    d = ImageDraw.Draw(img)

    d.ellipse([900, 140, 1220, 460], fill="#f2c14e")          # sun
    d.polygon([(0, 900), (420, 640), (860, 900), (0, 900)], fill="#9dba8f")   # far hill
    d.polygon([(520, 900), (1040, 610), (1400, 830), (1400, 900)], fill="#68a357")  # near hill
    d.rectangle([0, 880, W, H], fill="#a8d8c8")               # ground

    d.rectangle([300, 700, 760, 1030], fill="#f7ead1")        # house body
    d.polygon([(260, 710), (530, 500), (800, 710)], fill="#c66a4a")  # roof
    d.rectangle([470, 830, 590, 1030], fill="#6b4232")        # door
    d.rectangle([350, 760, 440, 850], fill="#7fbcd9")         # window
    d.rectangle([650, 760, 730, 850], fill="#7fbcd9")         # window
    d.rectangle([560, 520, 610, 620], fill="#b04a3a")         # chimney
    d.ellipse([980, 900, 1080, 1000], fill="#f2784b")         # bush
    d.ellipse([1080, 930, 1180, 1030], fill="#f2784b")

    img.save(path)
    print("wrote", path)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "examples/sample-illustration.png")
