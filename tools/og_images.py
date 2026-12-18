"""Make 1200x630 social preview images (og:image) for the home page, both papers and each subject.
Run once after changing subjects: python3 tools/og_images.py"""
import os, sys
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(__file__))
from build import PAPERS, PAPER_SUBJECTS, SUBJECTS, ROOT

OUT = os.path.join(ROOT, "site_src", "assets", "og")
def _pick(*c):
    for x in c:
        if os.path.exists(x): return x
    return c[-1]
BOLD = _pick("/usr/share/fonts/opentype/inter/Inter-Bold.otf", "/System/Library/Fonts/Supplemental/Arial Bold.ttf", "/Library/Fonts/Arial Bold.ttf")
REG = _pick("/usr/share/fonts/opentype/inter/Inter-Regular.otf", "/System/Library/Fonts/Supplemental/Arial.ttf", "/Library/Fonts/Arial.ttf")
BRAND, ACC = (59, 58, 168), (242, 159, 61)


def card(name, kicker, title, sub):
    im = Image.new("RGB", (1200, 630), BRAND)
    d = ImageDraw.Draw(im)
    for i in range(630):  # soft diagonal shade
        d.line([(0, i), (1200, i)], fill=(59 + i // 18, 58 + i // 40, 168 - i // 30))
    d.rounded_rectangle([60, 60, 1140, 570], 36, fill=(255, 255, 255))
    f = lambda p, s: ImageFont.truetype(p, s)
    d.text((110, 110), "PYQ", font=f(BOLD, 44), fill=(28, 32, 51))
    d.text((110 + d.textlength("PYQ", font=f(BOLD, 44)), 110), "Karo", font=f(BOLD, 44), fill=ACC)
    d.rounded_rectangle([110, 200, 110 + d.textlength(kicker, font=f(BOLD, 26)) + 36, 248], 24, fill=(238, 240, 251))
    d.text((128, 207), kicker, font=f(BOLD, 26), fill=BRAND)
    size = 64 if len(title) < 28 else 52
    words, lines, cur = title.split(), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if d.textlength(t, font=f(BOLD, size)) > 960:
            lines.append(cur); cur = w
        else:
            cur = t
    lines.append(cur)
    y = 285
    for l in lines[:2]:
        d.text((110, y), l, font=f(BOLD, size), fill=(28, 32, 51)); y += size + 14
    d.text((110, 490), sub, font=f(REG, 30), fill=(98, 106, 128))
    im.save(os.path.join(OUT, name), optimize=False)


os.makedirs(OUT, exist_ok=True)
card("og-home.png", "CTET 2018–2026", "Real CTET questions with official answers", "Paper 1 & Paper 2 · subject wise · year wise · free")
for p, info in PAPERS.items():
    card(f"og-{info['slug']}.png", f"CTET {info['short']}", f"{info['name']} previous year papers", "Official CBSE answer key · free practice, no login")
    for k in PAPER_SUBJECTS[p]:
        card(f"og-{info['slug']}-{SUBJECTS[k][0]}.png", f"CTET {info['short']}", f"{SUBJECTS[k][1]} PYQs", "Every question since 2018 · official CBSE answers")
print(sorted(os.listdir(OUT)))
