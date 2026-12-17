"""Parse CBSE CTET final answer key text (pdftotext -layout) into {(set, section): {qno: answer}}.
Letter codes per CBSE legend: A=1,2 B=1,3 C=1,4 D=2,3 E=2,4 F=3,4 Z=all (multiple answers accepted).
"""
import re, sys, json

LEGEND = {"A": [1, 2], "B": [1, 3], "C": [1, 4], "D": [2, 3], "E": [2, 4], "F": [3, 4], "Z": [1, 2, 3, 4]}


def parse(path):
    keys, cur = {}, None
    for line in open(path, encoding="utf-8", errors="replace"):
        m = re.search(r"Set\s*:-\s*(\w)\s+PAPER-[I]+-?\s*(.+?)\s*$", line)
        if m:
            cur = (m.group(1), m.group(2).strip())
            keys.setdefault(cur, {})
            continue
        if cur and "|" in line:
            for q, a in re.findall(r"(\d{1,3})\s+([1-4A-FZ])\s*(?=\|)", line):
                keys[cur][int(q)] = [int(a)] if a.isdigit() else LEGEND[a]
    return keys


if __name__ == "__main__":
    k = parse(sys.argv[1])
    for (s, sec), v in k.items():
        if s == sys.argv[2]:
            print(s, sec, len(v), min(v) if v else None, max(v) if v else None)
    json.dump({f"{s}|{sec}": v for (s, sec), v in k.items()}, open(sys.argv[3], "w"))
