"""Data files of the one-question-at-a-time practice page (docs/practice/).

  practice/data/index-<1|2>.json        what is in Paper 1 / Paper 2: topics, papers, and subject, topic, answer of every question
  practice/data/<date>-<1|2>-<subject>.json   the text of one paper's section, loaded when a question of it is opened
"""
import json, os, re
import weightage

ITEM = re.compile(r"(\(?[A-Za-z0-9]{1,3}[\).]|Assertion|Reason|Statement|कथन|तर्क|अभिकथन|कारण)")
DIRECTIONS = re.compile(r"Directions[^\n]*?(?:\n[^\n]*?)?(?:options?\s*[.:]|\(Q\. ?Nos?\.[^)]*\)\s*[.:]?)(?:\s*by selecting[\s\S]{0,60}?options?\s*\.)?\s*", re.S | re.I)


def clean(s):
    return re.sub(r"[ \t]+", " ", (s or "").replace(" ?", "?")).strip()


def flow(s):
    """Join lines wrapped by the booklet; keep statements and list items on their own lines."""
    out = ""
    for line in filter(None, (l.strip() for l in clean(s).split("\n"))):
        out += ("\n" if out and ITEM.match(line) else " " if out else "") + line
    return out


def passage(t):
    """{'p': text, 'v': 1 for a poem}, without the booklet's 'Directions' line, which the page replaces."""
    t = clean(t)
    m = DIRECTIONS.match(t)
    if m and m.end() < len(t):
        t = t[m.end():]
    t = re.sub(r"^that follow by selecting[\s\S]{0,60}?options?\s*[.:]?\s*", "", t)
    lines = [l.strip() for l in t.split("\n") if l.strip()]
    if not lines:
        return None
    longest = max(map(len, lines))
    if sum(map(len, lines)) / len(lines) < 55:
        return {"p": "\n".join(lines), "v": 1}
    return {"p": "".join(l + ("\n" if len(l) < .8 * longest else " ") for l in lines).strip()}


def record(q, slug, expl, expl_hi, hindi, doubts):
    d = {"q": flow(q["question"]), "o": [flow(o) for o in q["options"]]}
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
