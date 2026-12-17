import json, os, re, subprocess, sys
sys.path.insert(0, '/tmp/ppscripts')
import keys as K
T = '/tmp/all/bt/'
KEY = '/tmp/all/_text/KEY__ctet-official__answer-keys__'
# (session label, date, paper, set, booklet file prefix, key file)
PAPERS = [
 ("Dec 2018", "2018-12-09", "P1", "I", "2018-12__ctet-official__december-2018__CTET_December_2018_MAIN_PAPER_1", "CTET_December_2018_Answer_Key_Paper_1"),
 ("Dec 2018", "2018-12-09", "P2", "M", "2018-12__ctet-official__december-2018__CTET_December_2018_MAIN_PAPER_2", "CTET_December_2018_Answer_Key_Paper_2"),
 ("Jul 2019", "2019-07-07", "P2", "W", "2019-07__ctet-official__july-2019__CTET_July_2019_MAIN_PAPER_2", "CTET_July_2019_Answer_Key_Paper_2"),
 ("Dec 2019", "2019-12-08", "P1", "A", "2019-12__ctet-official__december-2019__CTET_December_2019_MAIN_PAPER_1", "CTET_December_2019_Answer_Key_Paper_1"),
 ("Dec 2019", "2019-12-08", "P2", "E", "2019-12__ctet-official__december-2019__CTET_December_2019_MAIN_PAPER_2", "CTET_December_2019_Answer_Key_Paper_2"),
 ("Jan 2021", "2021-01-31", "P1", "I", "2021-01__ctet-official__january-2021__CTET_January_2021_MAIN_PAPER_1", "CTET_January_2021_Answer_Key_Paper_1"),
 ("Jan 2021", "2021-01-31", "P2", "M", "2021-01__ctet-official__january-2021__CTET_January_2021_MAIN_PAPER_2", "CTET_January_2021_Answer_Key_Paper_2"),
 ("Aug 2023", "2023-08-20", "P1", "A", "2023-08__paper1_SetA.zip", "CTET_Aug23_Answer_Key_P1"),
 ("Aug 2023", "2023-08-20", "P2", "E", "2023-08__paper2_SetE.zip", "CTET_Aug23_Answer_Key_P2"),
 ("Jan 2024", "2024-01-21", "P1", "I", "2024-01__paper1_setI.zip", "CTET_Jan24_Answer_Key_P1"),
 ("Jan 2024", "2024-01-21", "P2", "M", "2024-01__paper2_setM.zip", "CTET_Jan24_Answer_Key_P2"),
 ("Jul 2024", "2024-07-07", "P1", "A", "2024-07__paper1_setA.zip", "CTET_July24_Answer_Key_P1"),
 ("Jul 2024", "2024-07-07", "P2", "I", "2024-07__paper2_setI.zip", "CTET_July24_Answer_Key_P2"),
 ("Dec 2024", "2024-12-15", "P1", "H", "2024-12__p1_set_H.zip", "CTET_Dec24_Answer_Key_P1"),
 ("Dec 2024", "2024-12-14", "P2", "D", "2024-12__p2_14Dec_set_D.zip", "CTET_Dec24_Answer_Key_P2"),
 ("Dec 2024", "2024-12-15", "P2", "L", "2024-12__p2_15Dec_set_L.zip", "CTET_Dec24_Answer_Key_P2"),
 ("Feb 2026", "2026-02-07", "P1", "S", "2026-02__p1_07Feb_Set-S.zip", "CTET_Feb26_Answer_Key_P1_07Feb2026"),
 ("Feb 2026", "2026-02-07", "P2", "W", "2026-02__p2_07Feb_Set-W.zip", "CTET_Feb26_Answer_Key_P2_07Feb2026"),
 ("Feb 2026", "2026-02-08", "P1", "B", "2026-02__p1_08Feb_Set-B.zip", "CTET_Feb26_Answer_Key_P1_08Feb2026"),
 ("Feb 2026", "2026-02-08", "P2", "G", "2026-02__p2_08Feb_Set-G.zip", "CTET_Feb26_Answer_Key_P2_08Feb2026"),
 ("Feb 2026", "2026-03-01", "P1", "K", "2026-02__p1_01March.zip", "CTET_Feb26_Answer_Key_P1_01March2026"),
 ("Feb 2026", "2026-03-01", "P2", "O", "2026-02__p2_01March.zip", "CTET_Feb26_Answer_Key_P2_01March2026"),
]
SECNAME = {"P1": {"I": "Child Development & Pedagogy", "II": "Mathematics", "III": "Environmental Studies", "IV": "English (Language I)", "V": "English (Language II)"},
           "P2": {"I": "Child Development & Pedagogy", "II": "Mathematics & Science", "III": "Social Studies", "IV": "English (Language I)", "V": "English (Language II)"}}

def keysec(keys, setc, paper, part):
    secs = [sec for (s, sec) in keys if s == setc]
    up = lambda x: x.upper()
    if part in ("IV", "V"):
        c = [x for x in secs if "ENGLISH" in up(x)]
    elif paper == "P1":
        c = [x for x in secs if "MAIN" in up(x)]
    elif part == "III":
        c = [x for x in secs if re.search(r"SOC|SOS", up(x))]
    else:
        c = [x for x in secs if re.search(r"MAT|SCI", up(x)) and not re.search(r"SOC|SOS", up(x))]
    return keys[(setc, c[0])] if c else {}

os.makedirs('/tmp/all/out', exist_ok=True)
summary = []
for sess, d, paper, setc, pre, kf in PAPERS:
    cands = []
    lay = [f for f in os.listdir('/tmp/all/_text/') if f.startswith(pre)]
    bt = [f for f in os.listdir(T) if f.startswith(pre)]
    srcs = []
    if lay:
        srcs.append(('/tmp/all/_text/' + lay[0], 'layout'))
        cs = f'/tmp/all/cs/{d}-{paper}-{setc}.txt'
        os.makedirs('/tmp/all/cs', exist_ok=True)
        subprocess.run(['python3', '/tmp/ppscripts/colsplit.py', '/tmp/all/_text/' + lay[0], cs], capture_output=True)
        srcs.append((cs, 'colsplit'))
    if bt:
        srcs.append((T + bt[0], 'bbox'))
    best = {}
    out = f'/tmp/all/out/{d}-{paper}-{setc}.json'
    runs = []
    for src, tag in srcs:
        subprocess.run(['python3', '/tmp/ppscripts/extract_v2.py', src, out, paper, setc, d, sess], capture_output=True)
        r = json.load(open(out))
        import qa
        r = [qa.validate(qa.clean_q(q), d) for q in r]
        runs.append((sum(not q['flags'] for q in r), tag, r))
    runs.sort(key=lambda x: -x[0])
    for _, tag, r in runs:
        for q in r:
            k = (q['part'], q['qno'])
            if k not in best or (best[k]['flags'] and not q['flags']):
                q['source'] = tag
                best[k] = q
    ROM = {"I": 1, "II": 2, "III": 3, "IV": 4, "V": 5}
    qs = [best[k] for k in sorted(best, key=lambda k: (ROM[k[0]], k[1]))]
    keys = K.parse(KEY + kf + '.txt')
    for q in qs:
        q['section'] = SECNAME[paper][q['part']]
        q['answer'] = keysec(keys, setc, paper, q['part']).get(q['qno'])
        if not q['answer']:
            q['flags'].append('no-official-key')
    json.dump(qs, open(out, 'w'), ensure_ascii=False, indent=1)
    from collections import Counter
    clean = sum(not q['flags'] for q in qs)
    summary.append((d, paper, setc, len(qs), clean, dict(Counter(q['part'] for q in qs)), dict(Counter(f for q in qs for f in q['flags']))))
for s in summary: print(s)
print('TOTAL', sum(s[3] for s in summary), 'clean', sum(s[4] for s in summary))
