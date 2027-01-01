"""Make the PNG and ICO versions of the site icon (Google does not read SVG icons). Run once after changing the icon:
python3 tools/icons.py"""
import os
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BOLD = next(f for f in ("/usr/share/fonts/opentype/inter/Inter-Bold.otf", "/System/Library/Fonts/Supplemental/Arial Bold.ttf", "/Library/Fonts/Arial Bold.ttf") if os.path.exists(f))

ASSETS, TOP = os.path.join(ROOT, "site_src", "assets"), os.path.join(ROOT, "site_src", "root")


def draw(size, round_corners=True):
    s = size * 8    # drawn large, then reduced, for smooth edges
    im = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, s - 1, s - 1], s * 7 // 32 if round_corners else 0, fill=(59, 58, 168))
    d.text((s / 2, s / 2), "PK", font=ImageFont.truetype(BOLD, s * 17 // 32), fill="white", anchor="mm")
    return im.resize((size, size), Image.LANCZOS)


for n in (96, 512):
    draw(n).save(os.path.join(ASSETS, f"icon-{n}.png"), optimize=True)
draw(180, False).convert("RGB").save(os.path.join(ASSETS, "icon-180.png"), optimize=True)    # the phone rounds the corners itself
draw(48).save(os.path.join(TOP, "favicon.ico"), sizes=[(16, 16), (32, 32), (48, 48)])
