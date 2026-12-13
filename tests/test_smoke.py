"""Smoke test: draw a small scene, number it, check the PDF is real.

Run: python tests/test_smoke.py
"""
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)

from PIL import Image, ImageDraw  # noqa: E402

from cbn import make_from_image, make_from_style  # noqa: E402


def scene(path):
    img = Image.new("RGB", (900, 900), "#a7d3f0")
    d = ImageDraw.Draw(img)
    d.ellipse([620, 90, 800, 270], fill="#f2c14e")
    d.polygon([(0, 620), (300, 420), (600, 620)], fill="#9dba8f")
    d.rectangle([0, 600, 900, 900], fill="#a8d8c8")
    d.rectangle([180, 500, 520, 760], fill="#f7ead1")
    d.polygon([(150, 505), (350, 350), (550, 505)], fill="#c66a4a")
    d.rectangle([300, 600, 390, 760], fill="#6b4232")
    img.save(path)


def main():
    tmp = tempfile.mkdtemp(prefix="cbn-test-")
    src = os.path.join(tmp, "scene.png")
    scene(src)

    meta = make_from_image(src, tmp, title="Test House", ncolors=7)
    pdf = meta["pdf"]
    assert os.path.exists(pdf), "no PDF written"
    size = os.path.getsize(pdf)
    assert size > 5000, "PDF looks empty (%d bytes)" % size
    assert meta["numbers"] >= 4, "expected several numbers, got %d" % meta["numbers"]
    assert os.path.exists(os.path.join(tmp, meta["slug"], "page.png"))

    meta2 = make_from_style("petals", ["#cdb4db", "#f2b8c6", "#f7e2a3"], tmp, title="Test Petals", seed=3)
    assert os.path.getsize(meta2["pdf"]) > 5000
    assert meta2["numbers"] >= 4

    # the command line entry point works too
    out = subprocess.run([sys.executable, "-m", "cbn", "style", "sunburst",
                          "--palette", "#f6c453,#e8875b,#d95f4b", "--title", "CLI Test",
                          "-o", tmp], cwd=ROOT, capture_output=True, text=True)
    assert out.returncode == 0, out.stderr
    assert os.path.exists(os.path.join(tmp, "cli-test", "cli-test.pdf"))

    print("smoke test OK: %s" % tmp)


if __name__ == "__main__":
    main()
