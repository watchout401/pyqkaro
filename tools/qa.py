"""Clean leftover Hindi/footer fragments and flag anything doubtful. Conservative: when unsure, flag."""
import re

HI_CHARS = "∑§ªÈáÊŸπ¥«◊‚∞ÁÿÃøË÷íÒ„ŒÄ˝åÕÉ≈⁄ÅêÇ•¬ãõ¸˙ÔÖ¿∫ß©‡ÌçÒÓ¤ü¢°ÆÉ"
HI_RUN = re.compile("[" + re.escape(HI_CHARS) + r"\u0900-\u097F][^\n]*")
FOOTER = re.compile(r"\s*(P-?I{1,2}\s*/\s*[A-Z]\b.*|\(\s*\d{1,2}\s*\)\s*[A-Z]?\s*$|\b[A-Z]\s*\(\d{1,2}\)\s*$|P-I{1,2}\s*\(\d+\)\s*[A-Z]?\s*$|\b[A-Z]{3}[–-]\d{2}[–-]I+.*$|\[\s*P\.T\.O\.?\s*\]?.*$)")


def strip_hi(t):
    if not t:
        return t
    out = []
    for line in t.split("\n"):
        m = HI_RUN.search(line)
        if m:
            hits = sum(c in HI_CHARS for c in m.group(0))
            if hits >= 2:
                line = line[:m.start()].rstrip()
        out.append(line)
    return "\n".join(l for l in out if l.strip())


def strip_nums(t, qno):
    t = re.sub(r"(?m)^\s*\d{1,3}\.\s*$\n?", "", t)
    t = re.sub(r"\s%d\.(?=\s|$)" % qno, "", t)
    return t.strip()


MONEY = re.compile(r"price|cost|sold|sells|buys|bought|rupee|discount|profit|loss|pay|paid|salary|interest|amount|note|spent|earn|fare|rate", re.I)


def norm(t, money):
    if not t:
        return t
    t = t.replace("´", "×").replace("¸", "÷").replace("Ð", "∠").replace("º", "°")
    if money:
        t = re.sub(r"(?<![\w₹])[TR`<]\s?(\d[\d,]*(?:\.\d+)?)\b", r"₹\1", t)
    t = re.sub(r"\b(m|cm|km|mm)\s([23])\b(?!\s*(?:cm|m|km|mm)\b)", lambda m: m.group(1) + "²³"[int(m.group(2)) - 2], t)
    return t


def clean_q(q):
    q["question"] = strip_nums(strip_hi(q["question"]), q["qno"])
    q["context"] = strip_hi(q["context"]) if q.get("context") else q.get("context")
    opts = []
    for o in q["options"]:
        o = strip_hi(o)
        o = FOOTER.sub("", o).strip()
        o = re.sub(r"\s+\d{1,3}\.$", "", o)
        o = re.sub(r"\s+P-I{1,2}(\s*/\s*[A-Z])?\s*$", "", o)
        opts.append(o)
    money = bool(MONEY.search(q["question"]))
    q["question"] = norm(q["question"], money)
    q["options"] = [norm(o, money) for o in opts]
    if q.get("context"):
        q["context"] = norm(q["context"], False)
    return q


def validate(q, edition):
    f = q["flags"]
    stem, opts = q["question"], q["options"]
    allt = stem + " " + " ".join(opts)
    if len(re.sub(r"\W", "", stem)) < 8:
        f.append("short-stem")
    if any(not o for o in opts):
        f.append("empty-option")
    if len(set(o.lower() for o in opts)) < 4:
        f.append("duplicate-options")
    if any(re.search(r"\(\s*[1-4]\s*\)", o) for o in opts) or re.search(r"\b(\d{1,3})\.\s.*\b\1\.\s", stem):
        f.append("merged-columns")
    if any(re.search(r"(^|\s)\d{2,3}\.\s", o) for o in opts):
        f.append("merged-next-question")
    if any(len(o) > 350 for o in opts) or len(stem) > 1500:
        f.append("too-long")
    if re.search("[" + re.escape(HI_CHARS) + r"\u0900-\u097F]", allt):
        f.append("hindi-residue")
    if re.search(r"[^\x00-\u024F\u0370-\u03FF\u2000-\u22FF\u2460-\u24FF\u25A0-\u25FF₹√π∠°²³₀-₉⁰-⁹]", allt):
        f.append("odd-chars")
    if q["part"] in ("II", "III") or q["paper"] == "P1" and q["part"] == "II":
        # symbols that the legacy fonts drop: two numbers separated only by spaces inside arithmetic
        if re.search(r"\d\s{2,}\d", stem) or re.search(r"\d\s{2,}\d", " ".join(opts)):
            f.append("lost-symbol")
        # degree sign rendered as 8 (e.g. 508 = 50°) in some editions
        if re.search(r"angle|∠|triangle|degree|°|parallelogram|quadrilateral|polygon", allt, re.I) and re.search(r"\b\d{1,3}8\b", allt) and "°" not in allt:
            f.append("degree-symbol")
    if re.search(r"(?<![\w.])o(?=\s*[,?)])|\bo\s*\?", stem):
        f.append("box-symbol")
    q["flags"] = sorted(set(f))
    return q
