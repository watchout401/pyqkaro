"""Extract English-side questions from a CTET main booklet (pdftotext -layout output).

Usage: python3 extract.py booklet.txt out.json PAPER SET DATE
Hindi lines in these booklets use a legacy (Chanakya-style) font encoding, so they are
detected and skipped here; Hindi conversion is a separate step.
Every question gets review flags; only clean questions are published.
"""
import json, re, sys

HINDI_MARK = re.compile(r"[\u0900-\u097F]|H\$|\{|\}|ü|¢|°|ß|©|‡|Ì|~|ç|Ò|Ó|¤|\$")
QSTART = re.compile(r"^\s{0,3}(\d{1,3})\.\s+(.*)$")
FOOTER = re.compile(r"CEF.?26|P\.T\.O|SPACE FOR ROUGH|Rough Work", re.I)
CTX_START = re.compile(r"^(Read the|Directions?\s*:|Answer the following|Study the|Look at)", re.I)
QRANGE = re.compile(r"Q\.?\s*Nos?\.?\s*(\d+)\s*[–-]\s*(\d+)")
PASSAGE_HDR = re.compile(r"^(Directions?\s*:\s*)?Read the (given |following |below )?(passage|extract|poem|stanza|excerpt|text|story)", re.I)
NEEDS_VISUAL = re.compile(r"\b(figure|diagram|map|graph|shown below|shown above|picture|image|underlined|bold|table given|pie chart|bar chart)\b", re.I)


def is_hindi(line):
    s = re.sub(r"_{2,}", "", line.strip())
    if not s:
        return False
    hits = len(HINDI_MARK.findall(s))
    letters = sum(c.isalpha() for c in s)
    return hits >= 2 or (letters > 0 and hits / letters > 0.08)


def split_options(text):
    """Split on (1)..(4) in order, so '(1)' inside an option text does not break it."""
    pos, idx = [], 0
    for k in "1234":
        m = re.compile(r"\(" + k + r"\)\s*").search(text, idx)
        if not m:
            return text, None
        pos.append(m)
        idx = m.end()
    stem = text[: pos[0].start()]
    opts = []
    for i, m in enumerate(pos):
        end = pos[i + 1].start() if i < 3 else len(text)
        o = re.sub(r"\s+", " ", text[m.end():end]).strip()
        o = re.sub(r"\s*CEF.?26.*$", "", o).strip()  # page footer glued to last option
        opts.append(o)
    return stem, opts


def parse(path, paper, setcode, date):
    lines = open(path, encoding="utf-8", errors="replace").read().splitlines()
    started = False
    qs, cur, part, mode = {}, None, None, None
    ctx_lines, ctx_range, contexts = [], None, []

    def close():
        nonlocal cur
        if cur and (cur["part"], cur["n"]) not in qs:
            qs[(cur["part"], cur["n"])] = cur
        cur = None

    for raw in lines:
        line = raw.rstrip()
        pm = re.search(r"PART\s*[—–-]*\s*([IVX]+)\b", line)
        if pm:
            started = True
            close(); part = pm.group(1); mode = None
            continue
        if not started:
            continue
        if FOOTER.search(line) and len(line.strip()) < 90:
            continue
        s = line.strip()
        m = QSTART.match(line)
        if m and mode == "ctx" and part in ("IV", "V") and int(m.group(1)) < 91:
            ctx_lines.append(s)  # numbered paragraph inside a passage, not a question
            continue
        if m and not is_hindi(m.group(2)):
            n = int(m.group(1))
            if 1 <= n <= 150:
                close()
                if mode == "ctx" and ctx_lines:
                    contexts.append((ctx_range, "\n".join(ctx_lines).strip(), part))
                    ctx_lines = []
                cur = {"n": n, "part": part, "lines": [m.group(2)], "ctxi": len(contexts) - 1 if contexts and contexts[-1][2] == part else None}
                mode = "en"
                continue
        if is_hindi(line):
            if mode == "en":
                close()
            if mode == "ctx" and ctx_lines:
                contexts.append((ctx_range, "\n".join(ctx_lines).strip(), part)); ctx_lines = []
            mode = "hi"
            continue
        if not s:
            continue
        if CTX_START.match(s) and mode != "en" or (mode == "en" and CTX_START.match(s) and (QRANGE.search(s) or PASSAGE_HDR.match(s))):
            close()
            mode, ctx_lines = "ctx", [s]
            r = QRANGE.search(s)
            ctx_range = (int(r.group(1)), int(r.group(2))) if r else None
            continue
        if mode == "en" and cur is not None:
            cur["lines"].append(s)
        elif mode == "ctx":
            ctx_lines.append(s)
    close()

    # comprehension block: 15 questions starting with the first question that follows an unranged passage
    block = {}
    for pt in ("IV", "V"):
        for key in sorted(k for k in qs if k[0] == pt):
            ci = qs[key].get("ctxi")
            if ci is not None and contexts[ci][0] is None and PASSAGE_HDR.match(contexts[ci][1]):
                block[pt] = (key[1], key[1] + 14)
                break
    out = []
    ROM = {"I": 1, "II": 2, "III": 3, "IV": 4, "V": 5}
    for key in sorted(qs, key=lambda k: (ROM.get(k[0], 9), k[1])):
        q = qs[key]; n = key[1]
        lo, hi = {"I": (1, 30), "II": (31, 90), "III": (31, 90), "IV": (91, 120), "V": (121, 150)}.get(q["part"], (0, -1))
        if not lo <= n <= hi:
            continue  # cover-page instructions etc.
        text = "\n".join(q["lines"])
        stem, opts = split_options(text)
        stem = re.sub(r"[ \t]+", " ", stem).strip()
        ctx = None
        for rng, c, _p in contexts:
            if rng and rng[0] <= n <= rng[1] and not c.lower().startswith("direction"):
                ctx = c
        b = block.get(q["part"])
        if ctx is None and q.get("ctxi") is not None and b and b[0] <= n <= b[1]:
            rng, c, _p = contexts[q["ctxi"]]
            if rng is None and PASSAGE_HDR.match(c):
                ctx = c
        flags = []
        if not opts or not all(opts):
            flags.append("options-not-parsed")
        if re.search(r"(^|\n)[\d\s]{3,}(\n|$)", stem) or (opts and any(re.fullmatch(r"[\d\s/.]+", o) and len(o.split()) > 2 for o in opts)):
            flags.append("math-layout")
        if NEEDS_VISUAL.search(stem):
            flags.append("needs-visual")
        if ctx is None and ((block.get(q["part"]) and block[q["part"]][0] <= n <= block[q["part"]][1]) or re.search(r"\b(the passage|the poem|the poet|the extract|the stanza|the author|the writer|the narrator)\b", stem, re.I)):
            flags.append("missing-passage")
        out.append({
            "id": f"ctet-{date}-{paper.lower()}-{setcode.lower()}-{q['part'].lower()}-q{n}",
            "exam": "CTET", "session": SESSION, "date": date,
            "paper": paper, "set": setcode, "qno": n, "part": q["part"],
            "context": ctx, "question": stem, "options": opts or ["", "", "", ""],
            "flags": flags,
        })
    return out


if __name__ == "__main__":
    src, dst, paper, setcode, date, SESSION = sys.argv[1:7]
    r = parse(src, paper, setcode, date)
    json.dump(r, open(dst, "w"), ensure_ascii=False, indent=1)
    clean = [q for q in r if not q["flags"]]
    print(f"{paper}-{setcode}: parsed {len(r)}, clean {len(clean)}, flagged {len(r)-len(clean)}")
    from collections import Counter as C
    print("per part:", dict(C(q['part'] for q in r)))
    from collections import Counter
    print(Counter(f for q in r for f in q["flags"]))
