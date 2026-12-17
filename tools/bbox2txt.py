"""Convert pdftotext -bbox-layout HTML into column-ordered plain text.
Each page: full-width lines stay in place; between them the left column is emitted before the right column.
Bilingual booklets put Hindi in one column; the extractor drops those lines later."""
import html, re, sys

PAGE = re.compile(r'<page width="([\d.]+)" height="([\d.]+)">(.*?)</page>', re.S)
LINE = re.compile(r'<line xMin="([\d.]+)" yMin="([\d.]+)" xMax="([\d.]+)" yMax="([\d.]+)">(.*?)</line>', re.S)
WORD = re.compile(r'<word xMin="([\d.]+)" yMin="([\d.]+)" xMax="([\d.]+)" yMax="([\d.]+)">(.*?)</word>', re.S)


def convert(src):
    doc = open(src, encoding="utf-8", errors="replace").read()
    out_pages = []
    for pm in PAGE.finditer(doc):
        W = float(pm.group(1)); mid = W / 2
        rows = []
        raw = [tuple(map(float, lm.group(1, 2, 3, 4))) for lm in LINE.finditer(pm.group(3))]
        from collections import Counter
        starts = Counter(round(x0 / 3) * 3 for x0, _, _, _ in raw if 0.40 * W < x0 < 0.75 * W)
        rstart = starts.most_common(1)[0][0] if starts and starts.most_common(1)[0][1] >= 4 else None
        for lm in LINE.finditer(pm.group(3)):
            ws = [(float(a), float(b), float(c), html.unescape(t)) for a, b, c, _, t in WORD.findall(lm.group(5))]
            if not ws:
                continue
            pieces = [ws]
            if rstart:
                for i in range(len(ws) - 1):
                    if ws[i][2] < rstart - 8 and ws[i + 1][0] >= rstart - 30 and ws[i + 1][0] - ws[i][2] > 4:
                        pieces = [ws[:i + 1], ws[i + 1:]]
                        break
            for pc in pieces:
                x0, y0, x1 = pc[0][0], min(w[1] for w in pc), pc[-1][2]
                if rstart:
                    col = "R" if x0 >= rstart - 30 else ("L" if x1 <= rstart - 8 else "F")
                else:
                    col = "F"
                rows.append([col, y0, x0, x1, " ".join(w[3] for w in pc)])
        # merge pieces of the same visual line inside a column
        rows.sort(key=lambda r: (r[0], round(r[1]), r[2]))
        merged = []
        for r in sorted(rows, key=lambda r: (r[1], r[2])):
            for m in merged:
                if m[0] == r[0] and abs(m[1] - r[1]) < 2.5 and r[2] > m[3] - 1:
                    gap = max(1, int((r[2] - m[3]) / 4))
                    m[4] += " " * min(gap, 6) + r[4]; m[3] = r[3]
                    break
            else:
                merged.append(list(r))
        merged.sort(key=lambda r: r[1])
        colmin = {c: min([r[2] for r in merged if r[0] == c] or [0]) for c in "LRF"}
        lines, seg = [], {"L": [], "R": []}

        def flush():
            for c in "LR":
                lines.extend(seg[c]); seg[c] = []
        for r in merged:
            ind = " " * int(round((r[2] - colmin[r[0]]) / 5.5))
            if r[0] == "F":
                flush(); lines.append(ind + r[4])
            else:
                seg[r[0]].append(ind + r[4])
        flush()
        out_pages.append("\n".join(lines))
    return "\f".join(out_pages)


if __name__ == "__main__":
    open(sys.argv[2], "w").write(convert(sys.argv[1]))
