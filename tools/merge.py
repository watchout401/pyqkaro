"""Merge extracted questions with parsed official keys, normalise legacy-font maths symbols,
and add review flags. Usage: python3 merge.py p1.json k1.json p2.json k2.json out.json"""
import json, re, sys

SECTION = {"P1": {"I": "Child Development & Pedagogy", "II": "Mathematics", "III": "Environmental Studies",
                  "IV": "English (Language I)", "V": "English (Language II)"},
           "P2": {"I": "Child Development & Pedagogy", "II": "Mathematics & Science",
                  "IV": "English (Language I)", "V": "English (Language II)"}}
KEYSEC = {"P1": lambda s, n: f"{s}|MAIN" if n <= 90 else f"{s}|01-English",
          "P2": lambda s, n: f"{s}|Math & Science" if n <= 90 else f"{s}|01-English"}
SUSPECT = re.compile(r"[çèøöæéêëì]")


def norm(t):
    if not t:
        return t
    t = t.replace("´", "×").replace("¸", "÷").replace("Ð", "∠").replace("º", "°")
    t = re.sub(r"(\d)\s*×\s*(\d)", lambda m: m.group(0), t)
    t = re.sub(r"\bT\s?(\d)", r"₹\1", t)
    return t


def main(p1, k1, p2, k2, out):
    res = []
    for pf, kf, paper in [(p1, k1, "P1"), (p2, k2, "P2")]:
        keys = json.load(open(kf))
        for q in json.load(open(pf)):
            n = q["qno"]
            key = keys.get(KEYSEC[paper](q["set"], n), {}).get(str(n))
            q["answer"] = key
            q["section"] = SECTION[paper].get(q["part"], q["part"])
            raw = q["question"] + " " + " ".join(q["options"])
            q["question"] = norm(q["question"])
            q["options"] = [norm(o) for o in q["options"]]
            q["context"] = norm(q["context"])
            if not key:
                q["flags"].append("no-official-key")
            if paper == "P2" and 31 <= n <= 60:
                # this booklet's font renders the decimal point as ×
                dec = lambda t: re.sub(r"(\d)\s?×\s?(\d)", r"\1.\2", t)
                q["question"] = dec(q["question"]); q["options"] = [dec(o) for o in q["options"]]
            units = lambda t: re.sub(r"\b(m|cm|km)\s([23])\b", lambda m: m.group(1) + "²³"[int(m.group(2)) - 2], t)
            q["question"] = units(q["question"]); q["options"] = [units(o) for o in q["options"]]
            if paper == "P1" and n == 32:
                q["question"] = q["question"].replace("- o,", "- □,").replace("at o ?", "at □ ?")
            if 31 <= n <= 60:
                sup = lambda t: re.sub(r"([a-z]) ([23])(?=\s*[+\-)=])", lambda m: m.group(1) + "²³"[int(m.group(2)) - 2], t)
                q["question"] = sup(q["question"]); q["options"] = [sup(o) for o in q["options"]]
            if paper == "P2" and 61 <= n <= 90:
                sub = lambda t: re.sub(r"([A-Z][a-z]?|\))\s?(\d)(?=[A-Za-z(); ,]|$)", lambda m: m.group(1) + "₀₁₂₃₄₅₆₇₈₉"[int(m.group(2))], t)
                q["question"] = sub(q["question"]); q["options"] = [sub(o) for o in q["options"]]
            if paper == "P2" and n == 35:
                q["question"] = "If 2A × A = B2A, where A and B are digits, then"
            if 31 <= n <= 60 and (re.search(r"(\s\d){3,}\s*$", q["question"]) or any(re.search(r"(\s\d){2,}\s*$", o) for o in q["options"])):
                if "math-layout" not in q["flags"]:
                    q["flags"].append("math-layout")  # fractions lost in text extraction
            if SUSPECT.search(raw):
                q["flags"].append("garbled-symbols")
            res.append(q)
    json.dump(res, open(out, "w"), ensure_ascii=False, indent=1)
    clean = [q for q in res if not q["flags"]]
    print("total", len(res), "clean", len(clean))
    from collections import Counter
    print(Counter(f for q in res for f in q["flags"]))


if __name__ == "__main__":
    main(*sys.argv[1:6])
