"""Build the static PYQ Karo site from data/*.json into docs/ (served by GitHub Pages).

Usage: python3 tools/build.py [--index]   (--index removes the noindex tag for launch)
All links are relative, so the site works at a project path (user.github.io/pyqkaro/) or a custom domain.
"""
import html, json, os, re, shutil, sys
from datetime import date

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "docs")
SITE = "PYQ Karo"
BASE_URL = os.environ.get("BASE_URL", "https://watchout401.github.io/pyqkaro/")
REPO = "https://github.com/watchout401/pyqkaro"
NOINDEX = "--index" not in sys.argv

PAPERS = {
    "P1": {"slug": "paper-1", "name": "Paper 1 (Classes I–V)"},
    "P2": {"slug": "paper-2", "name": "Paper 2 (Classes VI–VIII)"},
}
SECTION_ORDER = ["Child Development & Pedagogy", "Mathematics", "Mathematics & Science", "Social Studies",
                 "Environmental Studies", "English (Language I)", "English (Language II)"]


def setlabel(s):
    return f"{s} shift (computer-based test)" if s in ("Morning", "Evening") else f"Set {s}"


def esc(t):
    return html.escape(t or "", quote=True)


def para(t):
    """Keep the line breaks of statements/lists, join wrapped prose lines."""
    lines = [l.strip() for l in (t or "").split("\n") if l.strip()]
    out = []
    for l in lines:
        starts_item = re.match(r"^(\(?[ivxA-E]{1,4}[\).:]|[A-E]\s*:|[A-Z][a-z]+ \(?[A-Z]\)? ?:|Assertion|Reason|Statement|Step|Situation|Column|S[₁₂₃]|A[₁₂₃]|\d+\.)", l)
        if out and not starts_item and not out[-1].endswith((":", "?")):
            out[-1] += " " + l
        else:
            out.append(l)
    return "<br>".join(esc(l) for l in out)


def passage(t):
    lines = [l.strip() for l in (t or "").split("\n") if l.strip()]
    if not lines:
        return ""
    head, body = lines[0], lines[1:]
    poem = sum(len(l) < 60 for l in body) > len(body) * 0.6
    if poem:
        inner = "<br>".join(esc(l) for l in body)
    else:
        paras, cur = [], []
        for l in body:
            if re.match(r"^\d+\.\s", l) and cur:
                paras.append(" ".join(cur)); cur = []
            cur.append(l)
        if cur:
            paras.append(" ".join(cur))
        inner = "".join(f"<p>{esc(p)}</p>" for p in paras)
    return f'<details class="passage" open><summary>{esc(head)}</summary><div class="ptext{" poem" if poem else ""}">{inner}</div></details>'


def page(title, desc, body, depth, canonical, extra_head=""):
    up = "../" * depth
    robots = '<meta name="robots" content="noindex, nofollow">' if NOINDEX else ""
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
{robots}
<link rel="canonical" href="{esc(BASE_URL + canonical)}">
<link rel="stylesheet" href="{up}assets/style.css">
<link rel="icon" href="{up}assets/favicon.svg" type="image/svg+xml">
{extra_head}
</head>
<body>
<header class="top"><div class="wrap"><a class="brand" href="{up}index.html">PYQ<span>Karo</span></a>
<nav><a href="{up}ctet/index.html">CTET</a><a href="{up}about.html">How we check answers</a></nav></div></header>
<main class="wrap">
{body}
</main>
<footer class="wrap foot">Questions are from official CBSE CTET papers. Answers follow CBSE's final answer key.
Spotted a mistake? <a href="{REPO}/issues/new?title=Error%20report">Report it</a>.</footer>
<script src="{up}assets/quiz.js"></script>
</body>
</html>
"""


def qblock(q, i, link=None, show_qno=True):
    opts = "".join(
        f'<li><button class="opt" data-n="{k + 1}"><b>{k + 1}</b><span>{esc(o)}</span></button></li>'
        for k, o in enumerate(q["options"]))
    ans = ",".join(str(a) for a in q["answer"])
    badge = ('<span class="badge ok" title="Official key and our independent solve agree">✓ Double-checked</span>'
             if q["status"] == "verified" else
             '<span class="badge" title="Answer from CBSE\'s final answer key">Official CBSE key</span>')
    multi = ('<p class="note">CBSE accepted more than one option for this question.</p>' if len(q["answer"]) > 1 else "")
    head = f'<a href="{link}">Q{q["qno"]}</a>' if link else f"Q{q['qno']}"
    return f"""<article class="q" id="{anchor(q)}" data-ans="{ans}">
<div class="qhead"><span class="qno">{head if show_qno else ''}</span><span class="sec">{esc(q['section'])}</span>{badge}</div>
<div class="qtext">{para(q['question'])}</div>
<ol class="opts">{opts}</ol>
<div class="result" hidden></div>
<button class="reveal">Show answer</button>
<div class="answer" hidden>Correct answer: <b>Option {' or '.join(str(a) for a in q['answer'])}</b>{multi}</div>
</article>"""


def qslug(q):
    sec = {"I": "", "II": "", "III": "-sst" if q["paper"] == "P2" else "", "IV": "", "V": ""}[q["part"]]
    return f"ctet-{q['date']}-{PAPERS[q['paper']]['slug']}{sec}-q{q['qno']}"


def anchor(q):
    return qslug(q).split("-", 4)[-1]


def write(path, text):
    full = os.path.join(OUT, path)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    open(full, "w", encoding="utf-8").write(text)


def main():
    if os.path.isdir(OUT):
        shutil.rmtree(OUT)
    shutil.copytree(os.path.join(ROOT, "site_src", "assets"), os.path.join(OUT, "assets"))
    data = []
    for f in sorted(os.listdir(os.path.join(ROOT, "data"))):
        if f.endswith(".json"):
            data += json.load(open(os.path.join(ROOT, "data", f), encoding="utf-8"))
    live = [q for q in data if q["status"] != "flagged" and q["answer"]]
    urls = ["index.html", "ctet/index.html", "about.html"]

    # group by edition+paper
    groups = {}
    for q in live:
        groups.setdefault((q["session"], q["date"], q["paper"], q["set"]), []).append(q)

    cards = []
    for (session, d, paper, setc), qs in sorted(groups.items(), key=lambda kv: (kv[0][1], kv[0][2]), reverse=True):
        qs.sort(key=lambda q: q["qno"])
        pslug = f"{d}-{PAPERS[paper]['slug']}"
        qs.sort(key=lambda q: ({"I": 1, "II": 2, "III": 3, "IV": 4, "V": 5}[q["part"]], q["qno"]))
        secs = [s for s in SECTION_ORDER if any(q["section"] == s for q in qs)]
        # full paper quiz with section filter
        ctx_seen = set()
        blocks = []
        for i, q in enumerate(qs):
            if q["context"] and q["context"] not in ctx_seen:
                ctx_seen.add(q["context"])
                blocks.append(f'<div class="ctxwrap" data-sec="{esc(q["section"])}">{passage(q["context"])}</div>')
            blocks.append(f'<div data-sec="{esc(q["section"])}">{qblock(q, i, link="../q/" + qslug(q) + "/index.html")}</div>')
        tabs = "".join(f'<button class="tab" data-sec="{esc(s)}">{esc(s)} <small>({sum(q["section"] == s for q in qs)})</small></button>' for s in secs)
        title = f"CTET {session} {PAPERS[paper]['name']} ({date.fromisoformat(d).strftime('%d %b %Y')}) – {len(qs)} questions with answers"
        body = f"""<p class="crumbs"><a href="../../index.html">Home</a> › <a href="../index.html">CTET</a> › {esc(session)} {esc(PAPERS[paper]['name'])}</p>
<h1>CTET {esc(session)} · {esc(PAPERS[paper]['name'])} · {date.fromisoformat(d).strftime('%d %b %Y')}</h1>
<p class="lead">Exam held on {date.fromisoformat(d).strftime('%d %B %Y')}, {esc(setlabel(setc))}, English version.{' Paper 2 has two streams: Mathematics & Science and Social Studies. Pick yours with the buttons below.' if paper == 'P2' else ''} Tap an option to check it instantly.</p>
<div class="score" id="score">Score: <b>0</b> / 0 attempted</div>
<div class="tabs"><button class="tab active" data-sec="all">All ({len(qs)})</button>{tabs}</div>
<div id="quiz">{''.join(blocks)}</div>"""
        write(f"ctet/{pslug}/index.html", page(title, f"Practice all {len(qs)} questions of CTET {session} {PAPERS[paper]['name']} with the official CBSE answer key. Free, no login.", body, 2, f"ctet/{pslug}/"))
        urls.append(f"ctet/{pslug}/")
        cards.append((session, paper, pslug, len(qs), secs, d))

        # one page per question
        for i, q in enumerate(qs):
            prev_l = f'<a href="../{qslug(qs[i-1])}/index.html">← Q{qs[i-1]["qno"]}</a>' if i else "<span></span>"
            next_l = f'<a href="../{qslug(qs[i+1])}/index.html">Q{qs[i+1]["qno"]} →</a>' if i + 1 < len(qs) else "<span></span>"
            plain = re.sub(r"\s+", " ", q["question"])[:140]
            ld = {"@context": "https://schema.org", "@type": "Quiz", "name": f"CTET {session} {paper} Q{q['qno']}",
                  "about": q["section"], "educationalLevel": "CTET",
                  "hasPart": {"@type": "Question", "text": re.sub(r"\s+", " ", q["question"]),
                              "eduQuestionType": "Multiple choice",
                              "suggestedAnswer": [{"@type": "Answer", "text": o} for k, o in enumerate(q["options"]) if k + 1 not in q["answer"]],
                              "acceptedAnswer": [{"@type": "Answer", "text": q["options"][a - 1]} for a in q["answer"]]}}
            body = f"""<p class="crumbs"><a href="../../../index.html">Home</a> › <a href="../../index.html">CTET</a> › <a href="../../{pslug}/index.html">{esc(session)} {esc(PAPERS[paper]['name'])}</a> › Q{q['qno']}</p>
<h1 class="qh">CTET {esc(session)} {esc(paper.replace('P', 'Paper '))} · Question {q['qno']}</h1>
{passage(q['context']) if q['context'] else ''}
{qblock(q, 0, show_qno=False)}
<nav class="pn">{prev_l}<a href="../../{pslug}/index.html#{anchor(q)}">All questions</a>{next_l}</nav>
<p class="src">Source: CBSE CTET {esc(session)}, {esc(PAPERS[paper]['name'])}, {esc(setlabel(setc))}, Q{q['qno']}. Answer: CBSE final answer key.</p>"""
            write(f"ctet/q/{qslug(q)}/index.html",
                  page(f"{plain} | CTET {session} {paper} Q{q['qno']}", f"CTET {session} {PAPERS[paper]['name']} question {q['qno']} ({q['section']}) with the official answer. {plain}",
                       body, 3, f"ctet/q/{qslug(q)}/", f'<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>'))
            urls.append(f"ctet/q/{qslug(q)}/")

    paper_list = "".join(
        f'<a class="card" href="{{up}}ctet/{p}/index.html"><h3>CTET {esc(s)} · {esc(pp.replace("P", "Paper "))}</h3><p>{date.fromisoformat(dd).strftime("%d %b %Y")}</p><p class="muted">{n} questions · {", ".join(esc(x) for x in secs)}</p></a>'
        for s, pp, p, n, secs, dd in cards)
    total = len(live)
    verified = sum(q["status"] == "verified" for q in live)
    editions = len({q["session"] for q in live}); npapers = len(cards)
    home = f"""<section class="hero"><h1>Real CTET questions. Official answers. Free.</h1>
<p class="lead">Practise every CTET paper from 2018 to 2026, question by question. Every answer comes from CBSE's final answer key.</p>
<p><a class="btn" href="ctet/{cards[0][2]}/index.html">Start practising</a></p>
<div class="stats"><div><b>{total:,}</b><span>questions</span></div><div><b>{npapers}</b><span>papers · {editions} exams</span></div><div><b>0</b><span>logins needed</span></div></div></section>
<h2>Papers</h2><div class="grid">{paper_list.replace('{up}', '')}</div>"""
    write("index.html", page(f"{SITE} – CTET previous year questions with official answers", "Free CTET previous year question papers, question by question, with CBSE's official answer key. No login.", home, 0, ""))
    write("ctet/index.html", page("CTET previous year papers with answers | PYQ Karo", "All CTET previous year papers available on PYQ Karo.",
                                  f'<p class="crumbs"><a href="../index.html">Home</a> › CTET</p><h1>CTET previous year papers</h1><div class="grid">{paper_list.replace("{up}", "../").replace("../ctet/", "")}</div><p class="muted">Dec 2022 (computer-based) papers are being added.</p>', 1, "ctet/"))
    about = f"""<h1>How we check answers</h1>
<ol class="steps"><li><b>Official paper.</b> Questions are taken from the question booklets CBSE publishes on ctet.nic.in. The Dec 2022 exam was computer-based, so its shift papers were read from images with OCR and checked word by word against a CTET word list.</li>
<li><b>Official key.</b> Each answer comes from CBSE's <i>final</i> answer key (after candidate challenges). If CBSE accepted more than one option, we show all of them.</li>
<li><b>Independent solve.</b> Questions are being solved again without looking at the key. Where both agree they get a <span class="badge ok">✓ Double-checked</span> badge.</li>
<li><b>Automatic checks.</b> Every question passes checks for missing options, duplicate options, broken symbols, text from the Hindi column and text that spilled over from the next question, and OCR misreads. Anything that fails is held back.</li>
<li><b>Held back.</b> Questions whose figures, tables or maths symbols didn't come through cleanly are not published until they are fixed by hand.</li></ol>
<p>Current status: {total:,} questions live from {npapers} papers. {verified} of them have also been solved independently and match the key.</p>
<p>Found an error? <a href="{REPO}/issues/new?title=Error%20report">Tell us</a> and we'll fix it.</p>"""
    write("about.html", page("How PYQ Karo checks answers", "Our answer accuracy process.", about, 0, "about.html"))
    write("404.html", page("Page not found | PYQ Karo", "Not found", '<h1>Page not found</h1><p><a href="/pyqkaro/index.html">Go to the home page</a></p>', 0, "404.html"))
    today = date.today().isoformat()
    write("sitemap.xml", '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' +
          "".join(f"<url><loc>{BASE_URL}{u.replace('index.html', '')}</loc><lastmod>{today}</lastmod></url>\n" for u in urls) + "</urlset>\n")
    write("robots.txt", "User-agent: *\n" + ("Disallow: /\n" if NOINDEX else f"Allow: /\nSitemap: {BASE_URL}sitemap.xml\n"))
    write(".nojekyll", "")
    print(f"built {len(urls)} pages, {total} questions ({verified} double-checked), noindex={NOINDEX}")


if __name__ == "__main__":
    main()
