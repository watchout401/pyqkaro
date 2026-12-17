"""Run parse22 over every OCR'd Dec 2022 shift paper and write per-shift JSON."""
import json, os, re, sys, glob, collections
sys.path.insert(0, __import__("os").path.dirname(__file__))
import parse22
SRC = "/mnt/user-data/uploads/Downloads/ctet-official/_dec22"
OCR = "/tmp/d22/ocr"
KEY = parse22.load_key("/tmp/all/_text/KEY__ctet-official__answer-keys__CTET_Dec22_Answer_Key.txt")
vocab = set(json.load(open("/tmp/d22/vocab.json")))
MON = {"dec": "12", "jan": "01", "feb": "02"}
names = sorted(os.path.basename(p)[:-4] for p in glob.glob(SRC + "/*.pdf"))
skip = {"28dec_p1", "09jan2023_S2_l1_english_l2_hindi_p1"}
groups = collections.defaultdict(list)
for n in names:
    if n in skip: continue
    m = re.match(r"(\d\d)([a-z]{3})(\d{4})_([sS][12])_(.*)_p([12])$", n)
    dd, mon, yy, s, kind, p = m.groups()
    date = f"{yy}-{MON[mon]}-{dd}"; shift = "Morning" if s.lower() == "s1" else "Evening"
    groups[(date, shift, "P" + p)].append((n, kind))
tot = collections.Counter()
for (date, shift, paper), files in sorted(groups.items()):
    kinds = {k for _, k in files}
    allq = []
    for n, kind in files:
        if not os.path.exists(f"{OCR}/{n}.txt"):
            print("missing OCR", n); continue
        if paper == "P1": parts = {"I", "II", "III", "IV"}
        elif kind == "ms": parts = {"I", "II", "IV"}
        else: parts = {"III"} if "ms" in kinds else {"I", "III", "IV"}
        allq += parse22.run(f"{SRC}/{n}.pdf", f"{OCR}/{n}.txt", KEY.get((date, shift), {}), date, shift, parts, vocab)
    good = [q for q in allq if not q.get("bad")]
    for q in good:
        q["status"] = "flagged" if q["flags"] else "official-key"
    good.sort(key=lambda q: (["I", "II", "III", "IV"].index(q["part"]), q["qno"]))
    ids = collections.Counter(q["id"] for q in good)
    assert max(ids.values(), default=1) == 1, [i for i, c in ids.items() if c > 1][:3]
    out = f"/tmp/d22/out/ctet-{date}-{paper.lower()}-{shift.lower()}.json"
    json.dump(good, open(out, "w"), ensure_ascii=False, indent=1)
    c = collections.Counter(q["status"] for q in good)
    tot.update(c); tot["bad"] += len(allq) - len(good)
    print(date, shift, paper, len(allq), dict(c))
print("TOTAL", dict(tot))
