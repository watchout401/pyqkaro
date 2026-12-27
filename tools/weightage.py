"""Topic-wise weightage: how many marks each topic carries in an average CTET paper.

data/topics/topics.json gives one topic code for each question record, including the questions that are held back
from the site (their topic is usually clear even when a figure or a symbol is not). Questions that cannot be read
at all are left out of the file.

For each paper, a topic's marks = its share of the section's counted questions x the section's marks. In the language
sections, comprehension always has 15 marks and pedagogy 15 (CTET syllabus, Appendix I of the information bulletin), so
the two halves are scaled separately. The published figure is the plain average over the papers.
"""
import json, os
from collections import Counter, defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RECENT_FROM = "2024"
MARKS = {"sst": 60}          # every other section has 30 marks
MIN_SHARE = .45              # skip a paper's section when fewer of its questions than this could be counted

_MATHS_PED = {"t": "Maths pedagogy: methods, NCF & NEP", "e": "Errors, assessment & remedial teaching", "v": "Van Hiele levels of geometric thinking"}
_ENG = {"comp": "Reading comprehension (passages & poem)", "P": "Teaching methods & approaches", "R": "Teaching reading", "A": "Language acquisition & learning",
        "E": "Assessment, errors & remedial teaching", "G": "Grammar, vocabulary & nature of language", "M": "Multilingualism & language policy",
        "T": "Teaching-learning materials & literature", "O": "Listening & speaking", "W": "Teaching writing"}
TOPICS = {
    "cdp": {"H": "How children learn & problem solving", "N": "Inclusive education & diversity", "D": "Growth & development", "V": "Vygotsky’s theory",
            "P": "Piaget’s theory", "M": "Motivation & emotions", "C": "Child-centred & progressive education", "A": "Assessment & evaluation",
            "G": "Gender", "K": "Kohlberg’s moral development", "T": "Giftedness & creativity", "I": "Intelligence (Gardner)",
            "S": "Socialisation", "L": "Language & thought"},
    ("P1", "maths"): {**_MATHS_PED, "N": "Numbers & operations", "F": "Fractions & decimals", "G": "Geometry & shapes", "M": "Measurement, area & weight",
                      "T": "Time", "R": "Money", "D": "Data handling", "A": "Patterns"},
    ("P2", "maths"): {**_MATHS_PED, "N": "Number system", "A": "Algebra", "R": "Ratio, percentage & profit-loss", "G": "Geometry",
                      "M": "Mensuration", "D": "Data handling & probability"},
    "evs": {"m": "EVS pedagogy: methods & activities", "c": "Aims, scope & curriculum of EVS", "e": "Assessment in EVS", "V": "Travel, maps & places",
            "C": "Family, culture, work & play", "A": "Animals", "P": "Plants & forests", "O": "Food, farming & health", "W": "Water",
            "E": "Environment, fuels & disasters", "S": "Shelter"},
    "science": {"t": "Science pedagogy: methods & activities", "c": "Nature & aims of science", "e": "Assessment in science", "M": "Materials, metals & chemical changes",
                "B": "Plants, animals & microbes", "F": "Force, motion & pressure", "U": "Human body, nutrition & health", "L": "Light & sound",
                "R": "Natural resources, soil & environment", "E": "Electricity & magnetism", "H": "Heat & combustion", "S": "Stars & solar system"},
    "sst": {"t": "SST pedagogy: methods, sources & projects", "e": "Assessment in social science", "c": "Nature & aims of social science",
            "q": "Equality, gender, media & markets", "p": "Constitution, democracy & government", "n": "Modern history & freedom movement",
            "b": "Medieval history", "a": "Ancient history", "g": "Earth, maps & landforms", "w": "Climate, water & life on Earth",
            "r": "Resources, farming & industry"},
    "eng1": _ENG, "eng2": _ENG,
}
# codes that are about teaching the subject, not its content
PEDAGOGY = {"maths": "tev", "evs": "mce", "science": "tce", "sst": "tec"}


def topics_of(paper, k):
    return TOPICS.get((paper, k)) or TOPICS[k]


def tenths(vals, total):
    """Round to one decimal so that the figures still add up to the section's marks."""
    base = {t: int(v * 10 + 1e-9) for t, v in vals.items()}
    left = round(total * 10) - sum(base.values())
    for t in sorted(vals, key=lambda t: (-round(vals[t] * 10 - base[t], 6), t))[:left]:
        base[t] += 1
    return {t: n / 10 for t, n in base.items()}


def average(sections, k, total):
    """Mean marks of each topic over [(exam, Counter)]; returns (marks, number of papers)."""
    got = []
    for _, c in sections:
        c = Counter(c)
        room = total
        comp = 0
        if k in ("eng1", "eng2"):
            c.pop("comp", 0)
            room, comp = total / 2, total / 2
        n = sum(c.values())
        if n < room * MIN_SHARE:
            continue
        marks = {t: v * room / n for t, v in c.items()}
        if comp:
            marks["comp"] = comp
        got.append(marks)
    if not got:
        return {}, 0
    names = sorted({t for m in got for t in m})   # fixed order, so every build gives the same figures
    return tenths({t: sum(m.get(t, 0) for m in got) / len(got) for t in names}, total), len(got)


def compute(data, subject_of):
    """{(paper, subject): {"rows": [(code, name, marks, recent marks)], "papers", "recent", "counted", "total"}}"""
    codes = json.load(open(os.path.join(ROOT, "data", "topics", "topics.json"), encoding="utf-8"))
    cnt = defaultdict(lambda: defaultdict(Counter))
    for q in data:
        code = codes.get(q["id"])
        if code:
            cnt[(q["paper"], subject_of(q))][(q["date"], q["set"])][code] += 1
    out = {}
    for (paper, k), exams in cnt.items():
        total = MARKS.get(k, 30)
        names = topics_of(paper, k)
        sections = sorted(exams.items())
        allm, n = average(sections, k, total)
        rec, r = average([s for s in sections if s[0][0] >= RECENT_FROM], k, total)
        rows = sorted(((t, names[t], allm.get(t, 0), rec.get(t, 0)) for t in names), key=lambda x: (-x[2], x[1]))
        out[(paper, k)] = {"rows": rows, "papers": n, "recent": r, "counted": sum(sum(c.values()) for c in exams.values()), "total": total}
    return out
