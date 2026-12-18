"""Extract the Hindi text of Dec 2022 CBT questions.

The Dec 2022 shift papers print every question twice: English first, then Hindi. We OCR each page with
tesseract (hin+eng, see ocrhi.sh in the README), cut the text at the "[Question ID = n]" markers and keep the
Devanagari block of each question. Output: data/hindi/dec2022.json  {question-record id: {question, options}}.
Only questions whose Hindi passes the checks below are kept; the rest simply have no Hindi page.
"""
import glob, json, os, re, subprocess, sys
sys.path.insert(0, os.path.dirname(__file__))
import parse22

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = "/mnt/user-data/uploads/Downloads/ctet-official/_dec22"
OCR = "/tmp/hi/ocr"
MON = {"dec": "12", "jan": "01", "feb": "02"}
DEV = re.compile(r"[\u0900-\u097F]")
# option label as OCR reads it: (1) (2) ... but also () (\) (() (|) (l)
OPTH = re.compile(r"^\s*[\(\[{]\s*([^\s\)\]}]{0,3})\s*[\)\]}]\s*(.*)$")
DIG = {"१": "1", "२": "2", "३": "3", "४": "4"}


def clean(t, en):
    t = re.sub(r"\s+\|$", "।", t.strip())
    t = re.sub(r"\s*\|\s*$", "।", t)
    t = re.sub(r"(?<=\S)\s*।", " ।", t).replace(" ।", "।")
    if "(R)" in en:
        t = t.replace("(२)", "(R)")
    if "(A)" in en:
        t = re.sub(r"\(\s*[Aa48&\u096a\u096d]\s*\)", "(A)", t)
    return t.strip()


def parse_block(lines, en_opts, en_q):
    """lines: the OCR lines of one question segment (English + Hindi). Returns (stem, options) or None."""
    first = next((i for i, l in enumerate(lines) if len(DEV.findall(OPTH.sub(r"\2", l))) >= 4), None)
    if first is None:
        return None
    block = [l.rstrip() for l in lines[first:] if l.strip()]
    cand = [i for i, l in enumerate(block) if OPTH.match(l)]
    # keep the last run of 4 option labels; a digit label must match its position
    for k in range(len(cand) - 4, -1, -1):
        idx = cand[k:k + 4]
        ok = True
        for pos, i in enumerate(idx, 1):
            d = OPTH.match(block[i]).group(1)
            d = DIG.get(d, d)
            if re.search(r"[A-Za-z]", d) and d not in ("l", "I", "i"):
                ok = False          # a statement label such as (A) or (iv), not an option
            elif pos > 1 and d.isdigit() and int(d) != pos:
                ok = False
        if ok and idx[0] > 0:
            break
    else:
        return None
    stem = block[:idx[0]]
    opts = []
    for pos, i in enumerate(idx):
        end = idx[pos + 1] if pos < 3 else len(block)
        parts = [OPTH.match(block[i]).group(2)] + block[i + 1:end]
        o = clean(" ".join(p.strip() for p in parts if p.strip()), " ".join(en_opts))
        o = re.sub(r"^[\s'\")|(\\/!.,]+", "", o)
        eo = en_opts[pos] if pos < len(en_opts) else ""
        m = re.match(r"\(([A-Z])\)", eo)
        if m:
            o = re.sub(r"^(?:[A-Z8&\u096a\u096d]\)\s*)", "", o)
            o = f"({m.group(1)}) " + o.lstrip() if not o.startswith(f"({m.group(1)})") else o
        o = re.sub(r"^([A-Z])\)", r"(\1)", o)
        opts.append(o)
    stem = clean("\n".join(stem), en_q)
    return stem, opts


def digits(t):
    return re.findall(r"\d+", t.translate(str.maketrans("०१२३४५६७८९", "0123456789")))


def check(stem, opts, q):
    if not stem or len(DEV.findall(stem)) < 8 or any(not o for o in opts):
        return "empty"
    enw = {w.lower() for w in re.findall(r"[A-Za-z]+", q["question"] + " " + (q["context"] or "") + " " + " ".join(q["options"]))}
    if any(w.lower() not in enw for w in re.findall(r"[A-Za-z]+", stem)):
        return "latin-stem"
    if re.search(r"[®©¢£§~]", stem + " ".join(opts)):
        return "noise"
    if re.search(r"_{2,}|\.{4,}|…", q["question"]) and not re.search(r"_{2,}|\.{3,}|…|-{3,}", stem):
        return "blank"
    if re.search(r"[\u0966-\u096F]", stem + " ".join(opts)):
        return "dev-digit"
    caps = lambda x: sorted(re.findall(r"\b[A-Z]\b", x))
    if caps(q["question"] + " " + (q["context"] or "")) and not set(caps(q["question"] + " " + (q["context"] or ""))) <= set(caps(stem)):
        return "stem-letters"
    for ho, eo in zip(opts, q["options"]):
        if caps(eo) != caps(ho):
            return "opt-letters"
    for ho, eo in zip(opts, q["options"]):
        de, dh = digits(eo), digits(ho)
        if de and de != dh:
            return "digits"
        if not de and not DEV.search(ho) and not re.search(r"[A-Za-z]{2}", ho):
            return "opt-text"
        enw = {w.lower() for w in re.findall(r"[A-Za-z]+", eo + " " + q["question"])}
        if any(w.lower() not in enw for w in re.findall(r"[A-Za-z]+", ho)):
            return "latin"
    if digits(q["question"]) and set(digits(q["question"])) - set(digits(stem)):
        return "stem-digits"
    return None


def main():
    live = {}
    for f in glob.glob(os.path.join(ROOT, "data", "ctet-202[23]-*.json")):
        for q in json.load(open(f)):
            if q["status"] != "flagged" and q["answer"]:
                live[q["id"]] = q
    out, why = {}, {}
    for txt in sorted(glob.glob(OCR + "/*.txt")):
        n = os.path.basename(txt)[:-4]
        m = re.match(r"(\d\d)([a-z]{3})(\d{4})_([sS][12])_(.*)_p([12])$", n)
        if not m:
            continue
        dd, mon, yy, s, kind, p = m.groups()
        date = f"{yy}-{MON[mon]}-{dd}"; shift = "Morning" if s.lower() == "s1" else "Evening"
        pdf = f"{SRC}/{n}.pdf"
        t = subprocess.run(["pdftotext", pdf, "-"], capture_output=True, text=True).stdout
        order = [(int(a), b) for a, b in re.findall(r"Question ID = (\d+)\]\[Question Description = ([^\]]+?)\]", t)]
        text = open(txt).read().replace("\f", "\n").split("\n")
        segs, buf = [], []
        for l in text:
            if re.search(r"Question\s*ID|Description\s*=", l):
                mm = re.search(r"Question\s*ID\s*=\s*(\d+)", l)
                segs.append((int(mm.group(1)) if mm else None, buf)); buf = []
            else:
                buf.append(l)
        # align OCR segments with the PDF's question order: by number when it reads right, else by position
        if len(segs) != len(order):
            ids = {a for a, _ in order}
            segs = [(q, b) for q, b in segs if q in ids]
            pairs = [(dict(order)[q], b) for q, b in segs]
        else:
            pairs = [(order[i][1], b) for i, (_, b) in enumerate(segs)]
        for d, lines in pairs:
            try:
                paper, sec, qn = parse22.parse_desc(d)
            except ValueError:
                continue
            if sec not in parse22.SEC:
                continue
            part = parse22.SEC[sec][0]
            rid = f"ctet-{date}-{paper.lower()}-{shift.lower()}-{part.lower()}-q{qn}"
            q = live.get(rid)
            if not q or rid in out:
                continue
            r = parse_block(lines, q["options"], q["question"])
            if not r:
                why[rid] = "noparse"; continue
            stem, opts = r
            bad = check(stem, opts, q)
            if bad:
                why[rid] = bad; continue
            out[rid] = {"question": stem, "options": opts}
    os.makedirs(os.path.join(ROOT, "data", "hindi"), exist_ok=True)
    json.dump(out, open(os.path.join(ROOT, "data", "hindi", "dec2022.json"), "w"), ensure_ascii=False, indent=0, sort_keys=True)
    from collections import Counter
    print("hindi ok", len(out), "rejected", dict(Counter(why.values())), "of live", len(live))


if __name__ == "__main__":
    main()
