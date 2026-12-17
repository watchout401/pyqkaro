"""Keep only the left (English) column of a two-column bilingual booklet (pdftotext -layout output)."""
import re, statistics, sys

PAIR = re.compile(r"^(\s*)(\d{1,3})\.\s.*?\s{2,}(\2)\.(\s|$)")


HI = re.compile(r"[\u0900-\u097F]|H\$|\{|\}|ü|¢|‡|Ì|ç|Ò|Ó")


def split_page(page, default=None):
    lines = page.split("\n")
    cuts = []
    for l in lines:
        m = PAIR.match(l)
        if m and m.start(3) > 30:
            cuts.append(m.start(3))
    if cuts:
        cut = int(statistics.median(cuts))
    elif default:
        right = [l[default:] for l in lines if len(l) > default + 5]
        if not right or sum(bool(HI.search(r)) for r in right) < 0.5 * len(right):
            return page, None
        cut = default
    else:
        return page, None
    out = []
    for l in lines:
        if re.search(r"PART\s*[—–-]*\s*[IVX]+", l):
            out.append(l.rstrip()); continue
        left = l[:cut]
        # don't chop an English word that runs past the cut
        if len(l) > cut and l[cut - 1:cut].strip() and l[cut:cut + 1].strip():
            m = re.match(r"\S*", l[cut:])
            left = l[:cut] + m.group(0)
        left = left.rstrip()
        left = re.sub(r"(\S)\s+\d{1,3}\.$", r"\1", left)  # stray right-column number
        if re.fullmatch(r"\s{20,}\d{1,3}\.", left):
            left = ""
        out.append(left)
    return "\n".join(out), cut


def run(text):
    pages = text.split("\f")
    cs = [c for c in (split_page(p)[1] for p in pages) if c]
    default = int(statistics.median(cs)) if cs else None
    res, n = [], 0
    for p in pages:
        t, c = split_page(p, default)
        n += c is not None
        res.append(t)
    return "\f".join(res), n


if __name__ == "__main__":
    t, n = run(open(sys.argv[1], encoding="utf-8", errors="replace").read())
    open(sys.argv[2], "w").write(t)
    print("pages split:", n)
