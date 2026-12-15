"""
Turn a photo into ASCII art for the profile card.

Usage:
    python ascii_art.py me.jpg                # writes ascii.txt (76 cols wide; the card shrinks the font to fit)
    python ascii_art.py me.jpg --cols 42      # wider/narrower
    python ascii_art.py me.jpg --contrast 1.6 # punchier

For the dark-mode card, also run with --invert --out ascii_dark.txt\n\n
Tips: crop tight around your head/shoulders and use a plain or removed
background (remove.bg works great) - the background should end up as spaces.
Needs: pip install pillow
"""
import argparse
from PIL import Image, ImageEnhance, ImageOps

# Light -> dark. A light pixel gets a space, a dark pixel gets a dense character.
RAMP = " .'`^\",:;Il!i><~+_-?][}{1)(|/tfjrxnuvczXYUJCLQ0OZmwqpdbkhao*#MW&8%B@$"


def to_ascii(path, cols=40, contrast=1.3, invert=False):
    img = Image.open(path).convert("RGBA")
    alpha = img.getchannel("A")
    # Treat near-white pixels as background too (for photos without transparency).
    gray = img.convert("L")
    alpha = Image.eval(Image.merge("LA", (gray, alpha)).convert("RGBA"), lambda v: v).getchannel("A")
    if alpha.getextrema()[0] == 255:  # fully opaque: derive a mask from white background
        alpha = gray.point(lambda v: 0 if v > 245 else 255)

    bbox = alpha.point(lambda v: 255 if v > 20 else 0).getbbox()
    if bbox:
        gray, alpha = gray.crop(bbox), alpha.crop(bbox)

    # Stretch contrast using only the subject's pixels, then equalize so the face has detail.
    mask = alpha.point(lambda v: 255 if v > 128 else 0)
    gray = ImageOps.equalize(gray, mask=mask)
    gray = ImageEnhance.Contrast(gray).enhance(contrast)
    if invert:  # for dark backgrounds: bright skin = dense characters
        gray = ImageOps.invert(gray)

    # Monospace characters are about twice as tall as they are wide.
    rows = max(1, round(cols * gray.height / gray.width * 0.5))
    gray = gray.resize((cols, rows), Image.BOX)
    alpha = alpha.resize((cols, rows), Image.BOX)

    g, a = gray.load(), alpha.load()
    n = len(RAMP) - 1
    lines = []
    for y in range(rows):
        line = "".join(" " if a[x, y] < 128 else RAMP[max(1, n - round(g[x, y] / 255 * n))]
                       for x in range(cols))
        lines.append(line.rstrip())
    return "\n".join(lines)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("image")
    ap.add_argument("--cols", type=int, default=76)
    ap.add_argument("--contrast", type=float, default=1.3)
    ap.add_argument("--invert", action="store_true")
    ap.add_argument("--out", default="ascii.txt")
    a = ap.parse_args()
    art = to_ascii(a.image, a.cols, a.contrast, a.invert)
    with open(a.out, "w") as f:
        f.write(art + "\n")
    print(art)
    print(f"\n-> wrote {a.out} ({len(art.splitlines())} rows).")
