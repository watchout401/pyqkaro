"""OCR a Dec 2022 CBT question paper (questions are images). Writes one text file with
reconstructed lines; long horizontal gaps inside a line (fill-in blanks) become '_____'."""
import csv, io, os, subprocess, sys, tempfile

def ocr_page(png):
    tsv = subprocess.run(["tesseract", png, "-", "-l", "eng", "--psm", "4", "tsv"], capture_output=True, text=True,
                         env={**os.environ, "OMP_THREAD_LIMIT": "1"}).stdout
    lines = {}
    for r in csv.DictReader(io.StringIO(tsv), delimiter="\t", quoting=csv.QUOTE_NONE):
        if r["level"] != "5" or not r["text"].strip():
            continue
        k = (int(r["block_num"]), int(r["par_num"]), int(r["line_num"]))
        lines.setdefault(k, []).append((int(r["left"]), int(r["top"]), int(r["width"]), int(r["height"]), r["text"]))
    out = []
    for k, ws in lines.items():
        ws.sort()
        h = max(w[3] for w in ws)
        txt = ws[0][4]
        for a, b in zip(ws, ws[1:]):
            gap = b[0] - (a[0] + a[2])
            txt += (" _____ " if gap > max(45, 2.6 * h) else " ") + b[4]
        out.append((ws[0][1], ws[0][0], txt))
    out.sort()
    return "\n".join(" " * (x // 12) + t for _, x, t in out)

def main(pdf, dst):
    with tempfile.TemporaryDirectory() as td:
        subprocess.run(["pdftoppm", "-r", "150", "-gray", "-png", pdf, td + "/p"], check=True)
        pages = sorted(os.listdir(td))
        texts = [ocr_page(os.path.join(td, p)) for p in pages]
    open(dst, "w").write("\f".join(texts))

if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
