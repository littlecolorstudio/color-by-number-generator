"""A small named-color palette and nearest-name matching for color keys.

Color keys are easier to follow when each number maps to a name a person can
recognize ("Terracotta") instead of a hex string. Matching is done in RGB with
squared distance, and names already used on the page are skipped so no two
numbers ever share a label.
"""

NAMED_COLORS = {
    "Crimson": "#D94350", "Coral": "#F2784B", "Amber": "#F2A33C",
    "Golden Yellow": "#F2C14E", "Cream": "#F7EAD1", "Sage": "#9DBA8F",
    "Forest Green": "#3E7C4F", "Teal": "#2E8C8C", "Sky Blue": "#7FBCD9",
    "Deep Blue": "#2C4A7C", "Lavender": "#B4A7D6", "Plum": "#7C4A7C",
    "Rose": "#E8A2B4", "Terracotta": "#C66A4A", "Sand": "#E4CBA0",
    "Chocolate": "#6B4232", "Charcoal": "#3B3B3B", "Mint": "#A8D8C8",
    "Peach": "#F6C39A", "Olive": "#8A8A3C", "Turquoise": "#45B8AC",
    "Navy": "#22344F", "Blush": "#F2D1D1", "Copper": "#B87333",
    "Dark Plum": "#553152", "Deep Red": "#9E2B25", "Midnight Blue": "#1D3557",
    "Warm Brown": "#8A5A33", "Forest Night": "#24402E", "Dusty Blue": "#6E8FB2",
    "Mustard": "#D9A62E", "Brick": "#B04A3A", "Burgundy": "#6E2B3A",
    "Pink": "#F4A7C3", "Hot Pink": "#E35D9C", "Baby Blue": "#A7D3F0",
    "Leaf Green": "#68A357", "Pumpkin": "#E67E22", "Seafoam": "#93E2C8",
    "Orchid": "#C58ACF", "Slate": "#708090", "Maroon": "#7B2D26",
}


def hex2rgb(h):
    """'#RRGGBB' or 'RRGGBB' -> (r, g, b)."""
    h = h.strip().lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


NAMED_RGB = {n: hex2rgb(h) for n, h in NAMED_COLORS.items()}


def color_name(rgb, used=None):
    """Nearest palette name for an RGB triple, skipping names already in `used`."""
    best, best_d = None, 1e18
    for name, c in NAMED_RGB.items():
        if used and name in used:
            continue
        d = sum((int(a) - int(b)) ** 2 for a, b in zip(rgb, c))
        if d < best_d:
            best, best_d = name, d
    if best is None:  # every name taken: reuse the nearest one
        best = color_name(rgb)
    return best


def rgbhex(c):
    return "#%02X%02X%02X" % tuple(int(x) for x in c)
