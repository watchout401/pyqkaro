"""Data files of the one-question-at-a-time practice page (docs/practice/).

  practice/data/index-<1|2>.json        what is in Paper 1 / Paper 2: topics, papers, and subject, topic, answer of every question
  practice/data/try-<n>.json            sample questions for the home page, TRY_BATCH in each file
  practice/data/<date>-<1|2>-<subject>.json   the text of one paper's section, loaded when a question of it is opened
"""
import hashlib, json, os, re
import weightage

ITEM = re.compile(
    r"\((?:[1-9])\)|\(?(?:[A-Ha-h]|[ivx]{1,4}|[IVX]{1,4}|[ARS][1-4₁-₄])\)[\s:.–—-]?|(?:[A-H]|[IVX]{1,4}|[a-h]|[ivx]{1,4})\.\s|\d{1,2}\.\s+[A-Z“‘]"
    r"|(?:[A-H]|[IVX]{2,4}|[ARSF][1-4₁-₄])\s*[:–—]|[a-z]\s*:\s"
    r"|Assertion\b|Reason(?:ing)?\s*[(:]|(?:Statements?|Column|List|Step|Situation)\b\s?.{0,12}[:.–—-]|Column[\s–—-]*[A-DI]"
    r"|(?:Fuel|Medium|Group|Student|Set|Case)\s+(?:[A-Z]|[IVX]{1,4})\s?:"
    r"|Choose the|Select the (?:correct|most)|Which (?:one )?of the (?:following|above)|Options?\s*:"
    r"|(?:अभि|अधि)?कथन\s*[(:–-]|तर्क\s*[(:–-]|कारण\s*[(:–-]|(?:सही|उपयुक्त|उचित) विकल्प|विकल्प\s*:")
DIRECTIONS = re.compile(
    r"\s*(?:Directions?\s*:?\s*)?(?:Read|Study)\s+the\b"
    r"(?:\s*(?:\b(?:given|below|carefully|following|poetic|lines?|passage|poem|extract|stanzas?|autobiographical|story|and|answer|the|questions?|that|follows?|by|of|out"
    r"|choosing|selecting|best|correct|most|appropriate|options?|from|ones?|those|complete|statements)\b|[/,]|\((?:Q\.\s*Nos?\.)?[^()a-zA-Z]*(?:to)?[^()a-zA-Z]*\)))+"
    r"\s*[.:,]*(?:\s*\([\d\s–to-]+\))?\s*")


# A line break that the paper has and that must stay (rows of a table, lines of a poem) is stored as U+2028; a plain "\n" in the
# data is only where the booklet wrapped the line. In a passage, U+2028 next to another break is an empty line (a new stanza).
HARD = "\u2028"


def punct(s):
    """The booklets print "What is this ?", "drums , flute" and "Choose the correct option :"; take out that space."""
    return re.sub(r"(?<=[^\s:]) +:(?=\s*(?:\n|$))", ":", re.sub(r"(?<=\S) +(?=[?,;])", "", s or ""))


def clean(s):
    return punct(re.sub(r"[ \t]+", " ", s or "")).strip()


def flow(s):
    """Join lines wrapped by the booklet; keep statements, list items and the closing instruction on their own lines."""
    out = ""
    for line in filter(None, (l.strip(" \t") for l in clean(s).split("\n"))):
        new = out and (ITEM.match(line) or out[-1] in ":?" or line[0] == HARD or out[-1] == HARD)
        out += ("\n" if new else " " if out else "") + line
    return re.sub(r"[ \n]*\u2028[ \n\u2028]*", "\n", out).strip()


def strip_directions(t):
    """A passage without the booklet's 'Read the passage ...' line."""
    m = DIRECTIONS.match(t)
    return t[m.end():] if m and m.end() < len(t) else t


def is_verse(lines):
    """A poem: most lines start with a capital, or the lines are short and uneven. Prose from a narrow column is neither."""
    starts = sum(l.lstrip("‘“\"'(—- ")[:1].isupper() for l in lines) / len(lines)
    width = sorted(map(len, lines))[int(len(lines) * .9)]
    full = sum(len(l) >= .8 * width for l in lines) / len(lines)
    return len(lines) > 4 and (starts > .9 or width < 75 and (starts > .65 or full < .6))


def passage(t):
    """{'p': text, 'v': 1 for a poem}, without the booklet's 'Directions' line, which the page replaces."""
    t = strip_directions(clean(t))
    parts = re.split(r"(\s*[\n\u2028]\s*)", t)       # line, break, line, break, line ...
    lines = [l.strip() for l in parts[::2]]
    hard = [HARD in b for b in parts[1::2]]
    gap = [HARD in b and len(re.findall(r"[\n\u2028]", b)) > 1 for b in parts[1::2]]
    if not any(lines):
        return None
    if is_verse(lines):
        return {"p": lines[0] + "".join(("\n\n" if g else "\n") + l for g, l in zip(gap, lines[1:])), "v": 1}
    longest = max(map(len, lines))
    out = lines[0]
    for prev, l, h in zip(lines, lines[1:], hard):
        new = h or re.match(r"\d{1,2}\. ", l) or len(prev) < .8 * longest and re.search(r"[.!?:”’\"']$", prev)
        out += ("\n" if new else " ") + l
    return {"p": out}


def record(q, slug, expl, expl_hi, hindi, doubts):
    d = {"q": flow(q["question"]), "o": [flow(o) for o in q["options"]]}
    if q.get("underline"):
        d["u"] = q["underline"]
    if expl.get(slug):
        d["e"] = clean(expl[slug])
    if slug in hindi:
        h = hindi[slug]
        d["hq"], d["ho"] = flow(h["question"]), [flow(o) for o in h["options"]]
        if expl_hi.get(slug):
            d["he"] = clean(expl_hi[slug])
    if slug in doubts:
        d["r"] = 1
    return d


TRY_BATCH = 10


def write_try(live, write, subject_of, qslug, expl, expl_hi, hindi, doubts):
    """Short questions with Hindi text and both explanations, in a fixed mixed order. Returns how many there are."""
    out = []
    for q in live:
        k = qslug(q)
        if q["context"] or k not in hindi or not expl.get(k) or not expl_hi.get(k) or k in doubts or len(q["answer"]) != 1:
            continue
        r = record(q, k, expl, expl_hi, hindi, doubts)
        if max(len(r["q"]), len(r["hq"])) <= 150 and "\n" not in r["q"] + r["hq"] and max(map(len, r["o"] + r["ho"])) <= 60:
            out.append({"k": k, "s": subject_of(q), "a": str(q["answer"][0]), **r})
    out.sort(key=lambda r: hashlib.md5(r["k"].encode()).hexdigest())
    out = out[:len(out) // TRY_BATCH * TRY_BATCH]
    for i in range(0, len(out), TRY_BATCH):
        write(f"practice/data/try-{i // TRY_BATCH}.json", json.dumps(out[i:i + TRY_BATCH], ensure_ascii=False, separators=(",", ":")))
    return len(out)


def build(live, root, write, weights, subjects_of_paper, subject_of, qslug, expl, expl_hi, hindi, doubts):
    codes = json.load(open(os.path.join(root, "data", "topics", "topics.json"), encoding="utf-8"))
    hi_names = dict(l.rstrip("\n").split("|") for l in open(os.path.join(root, "data", "topics", "topics-hi.txt"), encoding="utf-8") if "|" in l)
    order = {"I": 1, "II": 2, "III": 3, "IV": 4, "V": 5}
    dump = lambda x: json.dumps(x, ensure_ascii=False, separators=(",", ":"))
    for paper, subs in subjects_of_paper.items():
        p = paper[1]
        topics = {k: [[code, name, hi_names[name], marks] for code, name, marks, _ in weights[(paper, k)]["rows"]] for k in subs}
        qs = sorted((q for q in live if q["paper"] == paper), key=lambda q: (order[q["part"]], q["qno"]))
        by = {}
        for q in qs:
            by.setdefault(q["date"], {}).setdefault(subject_of(q), []).append(q)
        papers = []
        for d in sorted(by, reverse=True):
            row = {}
            for k in subs:
                if k not in by[d]:
                    continue
                row[k] = [[q["qno"], codes.get(q["id"], ""), "".join(str(a) for a in q["answer"])] + ([1] if qslug(q) in hindi else []) for q in by[d][k]]
                ctx, seen, out = [], {}, {}
                for q in by[d][k]:
                    r = record(q, qslug(q), expl, expl_hi, hindi, doubts)
                    c = passage(q["context"]) if q["context"] else None
                    if c:
                        if q["context"] not in seen:
                            seen[q["context"]] = len(ctx)
                            ctx.append(c)
                        r["c"] = seen[q["context"]]
                    out[q["qno"]] = r
                write(f"practice/data/{d}-{p}-{k}.json", dump({"c": ctx, "q": out}))
            sets = {q["set"] for q in qs if q["date"] == d} & {"Morning", "Evening"}
            papers.append([d, sets.pop() if sets else "", row])
        write(f"practice/data/index-{p}.json", dump({"t": topics, "p": papers}))
