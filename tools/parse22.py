"""Parse OCR text of a Dec 2022 CBT paper into question records and attach the official key."""
import json, re, subprocess, sys
sys.path.insert(0, __import__("os").path.dirname(__file__))
import qa

SEC = {"CDP": ("I", "Child Development & Pedagogy"), "MATHS": ("II", "Mathematics"), "EVS": ("III", "Environmental Studies"),
       "MSC": ("II", "Mathematics & Science"), "SSC": ("III", "Social Studies"), "ENGLISH": ("IV", "English (Language I)")}
QS = re.compile(r"^\s*(\d{1,3})\s?\)\s*(.*)$")
OPT = re.compile(r"^\s*[\(\[{]?\s*([1-4])\s*[\)\]}]\s*(.*)$")


def descs(pdf):
    t = subprocess.run(["pdftotext", pdf, "-"], capture_output=True, text=True).stdout.split("\f")
    return [re.findall(r"Question Description = (CTET_\w+?)\]", p) for p in t]


DEBUG = None


def fix_labels(t):
    """Repair OCR'd statement labels such as (A) (B) (C) (D)."""
    t = re.sub(r"^Tf\b", "If", t)
    t = re.sub(r"(?<=[\d\w)])\s?—\s?(?=[\d\w(])", " − ", t) if re.search(r"\d", t) else t
    t = re.sub(r"\)(?=[a-z])", ") ", t)
    t = re.sub(r"\bnof(?=[a-z]{2,})", "not ", t)
    t = re.sub(r"\bnof\b", "not", t)
    t = re.sub(r"\(?©\)?", "(C)", t)
    t = re.sub(r"\(([A-D])(?=\s|and\b)", r"(\1)", t)
    t = re.sub(r"(?<![\w(])([A-D])\)", r"(\1)", t)
    if re.search(r"\([A-C]\)", t):
        t = re.sub(r"(?<![\w(])[0O]\)", "(D)", t)
    return t


def parse_desc(d):
    m = re.match(r"CTET_(P[12])_PART_(\d)_(\w+?)_SET_\d+(?:_(\w+))?_Q(\d+)$", d)
    if m:
        paper, part, sec, lang, qn = m.groups()
        if sec.startswith("LANGUAGE") or sec.startswith("L"):
            sec = lang if lang else sec
        if part in "45" and lang:
            sec = lang
        return paper, sec, int(qn)
    m = re.match(r"S\d+_(.+?)_Q(\d+)$", d)
    if m:
        name, qn = m.groups()
        sec = {"CDP": "CDP", "Maths": "MSC", "Science": "MSC", "Social": "SSC", "English": "ENGLISH", "Hindi": "HINDI"}.get(name.split()[0], name)
        return "P2", sec, int(qn)
    raise ValueError(d)


def load_key(path):
    keys, cur = {}, None
    for line in open(path, errors="replace"):
        m = re.search(r"Exam date : (\d\d)\.(\d\d)\.(\d{4})\s+Exam Shift : (\w+)", line)
        if m:
            cur = (f"{m.group(3)}-{m.group(2)}-{m.group(1)}", m.group(4)); keys.setdefault(cur, {}); continue
        if cur:
            for q, sec, k in re.findall(r"(\d{3}) ([A-Z]+)\s+(DROP|[\d,]+)", line):
                keys[cur].setdefault((sec, int(q)), k)
    return keys


def chunks(page):
    lines = page.split("\n")
    starts = [i for i, l in enumerate(lines) if QS.match(l) and not re.match(r"^\s*\d+\)\s*$", l)]
    return [lines[a:b] for a, b in zip(starts, starts[1:] + [len(lines)])]


def parse_chunk(ls):
    m = QS.match(ls[0])
    stem = [m.group(2)]; opts = {}; cur = None; ind4 = None
    for l in ls[1:]:
        if re.search(r"Question ID|Option ID", l):
            break
        om = OPT.match(l)
        if om and int(om.group(1)) == len(opts) + 1:
            cur = int(om.group(1)); opts[cur] = om.group(2).strip()
            ind = len(l) - len(l.lstrip())
            if cur == 4:
                ind4 = ind
            continue
        if cur is None:
            stem.append(l.strip())
        elif cur < 4:
            opts[cur] += " " + l.strip()
        else:
            ind = len(l) - len(l.lstrip())
            if ind4 is not None and ind > ind4 and not OPT.match(l):
                opts[4] += " " + l.strip()
            else:
                break
    return [s for s in stem if s], [opts.get(i, "").strip() for i in range(1, 5)]


def split_passage(stem):
    if not re.match(r"(Directions?|Read the)", stem[0], re.I) or len(stem) < 4:
        return None, "\n".join(stem)
    for i in range(len(stem) - 2, 0, -1):
        if re.search(r"[.!?’'”\"]$", stem[i]):
            return "\n".join(stem[:i + 1]), "\n".join(stem[i + 1:])
    return None, "\n".join(stem)


def run(pdf, ocr_txt, key, date, shift, only_parts, vocab):
    t = subprocess.run(["pdftotext", pdf, "-"], capture_output=True, text=True).stdout
    idmap = {int(a): b for a, b in re.findall(r"Question ID = (\d+)\]\[Question Description = ([^\]]+?)\]", t)}
    text = "\n".join(open(ocr_txt).read().split("\f"))
    # P2 layout puts "8)" on its own line: join it with the next non-empty line
    text = re.sub(r"(?m)^(\s*\d{1,3}\))\s*\n\s*(?=\S)", r"\1 ", text)
    segs, buf = [], []
    TOK = ["cdp", "maths", "evs", "science", "social", "english", "hindi"]
    def tok(x):
        x = x.lower()
        return next((t for t in TOK if t in x), None)
    bydesc = {}
    for qid_, d_ in idmap.items():
        mq = re.search(r"_Q(\d+)$", d_)
        if mq and tok(d_):
            bydesc[(tok(d_), int(mq.group(1)))] = qid_
    for l in text.split("\n"):
        if not re.search(r"Question|Description", l):
            buf.append(l); continue
        qid = None
        md = re.search(r"Descr\w*\s*=?\s*(.*?)_Q(\d+)", l)
        if md and tok(md.group(1)):
            qid = bydesc.get((tok(md.group(1)), int(md.group(2))))
        if qid is None:
            m = re.search(r"Question\s*ID\s*=\s*(\d+)", l)
            if m and int(m.group(1)) in idmap:
                qid = int(m.group(1))
        if qid is not None:
            segs.append((qid, buf)); buf = []
        else:
            buf.append(l)
    seen = set()
    pairs = []
    for qid, lines in segs:
        d = idmap.get(qid)
        if not d or qid in seen:
            continue
        seen.add(qid)
        starts = [i for i, l in enumerate(lines) if QS.match(l) and not re.match(r"^\s*\d+\)\s*$", l)]
        # exactly one English question start expected (Hindi has no "N)" prefix)
        if DEBUG is not None and len(starts) != 1:
            DEBUG.append((d, len(starts), lines))
        if not starts:
            # question number lost in OCR: stem begins after the last option-ID / topic line
            last = max([i for i, l in enumerate(lines) if re.search(r"Option|Topic|\[Q", l)], default=-1)
            rest = [i for i in range(last + 1, len(lines)) if lines[i].strip()]
            if rest and not OPT.match(lines[rest[0]]):
                lines = lines[:]
                lines[rest[0]] = "0) " + re.sub(r"^[^A-Za-z(]*", "", lines[rest[0]])
                starts = [rest[0]]
        pairs.append((lines[starts[0]:] if starts else None, d))
    for qid, d in idmap.items():
        if qid not in seen:
            pairs.append((None, d))
    out = []
    for c, d in pairs:
        if True:
            paper, sec, qn = parse_desc(d)
            if sec not in SEC or SEC[sec][0] not in only_parts:
                continue
            if c is None:
                out.append({"bad": True, "sec": sec, "qno": qn, "paper": paper}); continue
            stem, opts = parse_chunk(c)
            stem, opts = [fix_labels(x) for x in stem], [fix_labels(o) for o in opts]
            ctx, question = split_passage(stem)
            part, secname = SEC[sec]
            k = key.get((sec, qn))
            ans = [int(x) for x in k.split(",")] if k and re.fullmatch(r"[1-4](,[1-4])*", k) else None
            q = {"id": f"ctet-{date}-{paper.lower()}-{shift.lower()}-{part.lower()}-q{qn}", "exam": "CTET", "session": "Dec 2022",
                 "date": date, "paper": paper, "set": shift, "qno": qn, "part": part, "context": ctx,
                 "question": question, "options": opts, "flags": [], "section": secname, "answer": ans, "source": "ocr"}
            if not ans:
                q["flags"].append("no-official-key")
            q = qa.validate(qa.clean_q(q), date)
            # OCR sanity: most words must be real English words seen elsewhere in CTET papers
            for txt, thr, tag in [(question, 0.85, "ocr-stem"), (" ".join(opts), 0.75, "ocr-options")]:
                ws = [w.lower() for w in re.findall(r"[A-Za-z]{3,}", txt) if not w[0].isupper() or w.lower() in vocab]
                if ws and sum(w in vocab for w in ws) / len(ws) < thr:
                    q["flags"].append(tag)
            if re.search(r"[®©*|~^¢£§]|\(\)|\b(cm|m|km)\?", question + " ".join(opts)):
                q["flags"].append("ocr-noise")
            if ctx:
                ws = [w.lower() for w in re.findall(r"[A-Za-z]{3,}", ctx) if not w[0].isupper()]
                if ws and sum(w in vocab for w in ws) / len(ws) < 0.8:
                    q["flags"].append("ocr-passage")
            out.append(q)
    return out
