"""Build the static PYQ Karo site from data/*.json into docs/ (served by GitHub Pages).

Usage: python3 tools/build.py [--index]   (--index removes the noindex tag for launch)
All links are relative, so the site works at a project path (user.github.io/pyqkaro/) or a custom domain.

Site map:
  /                                   home: paper cards, subject-wise, year-wise, FAQ
  /ctet/                              CTET hub
  /ctet/paper-1/subject-wise/         subject list          /ctet/paper-1/year-wise/   paper list
  /ctet/paper-1/<subject>/[page-N/]   subject quiz, 25 questions a page
  /ctet/<date>-paper-1/[page-N/]      one exam paper, 25 questions a page
  /ctet/q/<slug>/                     one question
  /ctet/paper-1/weightage/            marks per topic in an average paper (tools/weightage.py)
  /bookmarks/                         questions starred in this browser
  /practice/                          one question at a time, topics, papers, timed test, revision (tools/appdata.py, assets/app.js)
"""
import hashlib, html, json, os, re, shutil, sys
from datetime import date
BUILD_DAY = date.today().isoformat()
from urllib.parse import urlparse
import appdata, weightage

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "docs")
SITE = "PYQ Karo"
BASE_URL = os.environ.get("BASE_URL", "https://pyqkaro.in/")
BASE_PATH = urlparse(BASE_URL).path
REPO = "https://github.com/watchout401/pyqkaro"
CONTACT_EMAIL = ""    # shown on the contact page and in the privacy note when filled in. It is public, so use an address made for the site.
NOINDEX = "--index" not in sys.argv
# Cloudflare Web Analytics (cookie-free visitor count). The token is a public site id, not a secret.
# "spa": false because every page is a full load; otherwise a #q5 jump inside a page counts as another view.
ANALYTICS = ("<!-- Cloudflare Web Analytics --><script type='module' src='https://static.cloudflareinsights.com/beacon.min.js' "
             """data-cf-beacon='{"token": "2278a09e7e4341b49868361b9d584c9f", "spa": false}'></script><!-- End Cloudflare Web Analytics -->""")
PER_PAGE = 25
EXPL = {}
EXPL_HI = {}
DOUBTS = set()
OGIMG = {}
HIQ = {}   # question slug -> {"question", "options"} in Hindi (data/hindi/*.json)
SUBJ_HI = {"cdp": "बाल विकास एवं शिक्षाशास्त्र", "maths": "गणित", "evs": "पर्यावरण अध्ययन", "science": "विज्ञान", "sst": "सामाजिक अध्ययन",
           "eng1": "अंग्रेज़ी (भाषा I)", "eng2": "अंग्रेज़ी (भाषा II)"}
PAPER_HI = {"P1": "पेपर 1", "P2": "पेपर 2"}
SHIFT_HI = {"Morning": "सुबह की पाली", "Evening": "शाम की पाली"}
MONTH_HI = ["जनवरी", "फ़रवरी", "मार्च", "अप्रैल", "मई", "जून", "जुलाई", "अगस्त", "सितंबर", "अक्टूबर", "नवंबर", "दिसंबर"]


def fdate_hi(d):
    y, m, dd = d.split("-")
    return f"{int(dd)} {MONTH_HI[int(m) - 1]} {y}"


def _ver(name):
    """Short content hash so browsers fetch new CSS/JS after each deploy."""
    return hashlib.md5(open(os.path.join(ROOT, "site_src", "assets", name), "rb").read()).hexdigest()[:8]


VER = {n: _ver(n) for n in ("style.css", "quiz.js", "app.js")}
VER["data"] = hashlib.md5(b"".join(open(os.path.join(ROOT, "data", f), "rb").read() for f in sorted(os.listdir(os.path.join(ROOT, "data"))) if f.endswith(".json"))).hexdigest()[:8]

PAPERS = {
    "P1": {"slug": "paper-1", "name": "Paper 1 (Classes I–V)", "short": "Paper 1", "who": "primary teachers (Classes I–V)"},
    "P2": {"slug": "paper-2", "name": "Paper 2 (Classes VI–VIII)", "short": "Paper 2", "who": "upper primary teachers (Classes VI–VIII)"},
}
# subject key -> (slug, display name, short code)
SUBJECTS = {
    "cdp": ("child-development-and-pedagogy", "Child Development & Pedagogy", "CD"),
    "maths": ("mathematics", "Mathematics", "MA"),
    "evs": ("environmental-studies", "Environmental Studies", "EV"),
    "science": ("science", "Science", "SC"),
    "sst": ("social-studies", "Social Studies", "SS"),
    "eng1": ("english-language-1", "English (Language I)", "E1"),
    "eng2": ("english-language-2", "English (Language II)", "E2"),
}
PAPER_SUBJECTS = {"P1": ["cdp", "maths", "evs", "eng1", "eng2"], "P2": ["cdp", "maths", "science", "sst", "eng1", "eng2"]}

SUBJECT_TEXT = {
    "cdp": ("Child Development & Pedagogy (CDP) is the one section every CTET candidate attempts, in both papers. It has 30 questions worth 30 marks.",
            ["Growth and development, heredity and environment", "Piaget, Vygotsky and Kohlberg", "Inclusive education and learners with special needs",
             "Learning, motivation and assessment (CCE, formative and summative)", "Progressive and constructivist classrooms, NCF 2005, RTE Act"],
            "CBSE repeats ideas, not exact questions. Practise the previous year questions here, note why each wrong option is wrong, and revise the theorists' key terms."),
    "maths": ("The Mathematics section has 30 questions: about 15 on content and 15 on the pedagogy of teaching maths.",
              ["Numbers, fractions, decimals and percentages", "Geometry, shapes, perimeter and area", "Data handling and patterns",
               "Algebra and ratio (Paper 2)", "Pedagogy: the nature of maths, errors, remedial teaching, evaluation"],
              "Solve each question yourself before tapping an option. The pedagogy questions follow a clear pattern, so practising past papers quickly raises your score."),
    "evs": ("Environmental Studies (EVS) appears only in Paper 1. It has 30 questions: about 15 on content and 15 on how EVS is taught.",
            ["Family and friends, food, shelter, water, travel", "Plants, animals and our surroundings", "Things we make and do",
             "Concept and scope of EVS, learning principles", "Activities, experiments, CCE and teaching material"],
            "Questions on content come straight from NCERT EVS books for Classes III–V. Pedagogy questions favour activity-based, child-centred answers."),
    "science": ("Science is half of the Mathematics & Science section of Paper 2. It has 30 questions: about 20 on content and 10 on pedagogy.",
                ["Food, materials and the world of the living", "Moving things, people and ideas", "How things work: electricity, magnets, light",
                 "Natural phenomena and natural resources", "Pedagogy: inquiry, problem solving, innovation, evaluation"],
                "Content questions follow NCERT science books for Classes VI–VIII. In pedagogy questions, look for the inquiry-based option."),
    "sst": ("Social Studies is the alternative to Mathematics & Science in Paper 2. It has 60 questions: about 40 on content and 20 on pedagogy.",
            ["History: from early societies to the national movement", "Geography: the earth, resources, agriculture", "Social and political life: democracy, government, the Constitution",
             "Pedagogy: the nature of social science, projects, sources, evaluation"],
            "Content questions follow NCERT Social Science books for Classes VI–VIII. For pedagogy, prefer answers that build critical thinking and use primary sources."),
    "eng1": ("English as Language I has 30 questions: two reading passages (prose and poem) and pedagogy of language development.",
             ["Unseen prose and poem comprehension", "Grammar and vocabulary from the passages", "Language acquisition, learning and teaching",
              "Listening, speaking, reading and writing skills", "Remedial teaching and evaluating language proficiency"],
             "Read the questions before the passage, then find each answer in the text. Pedagogy questions repeat across years, so practise them all."),
    "eng2": ("English as Language II has 30 questions on comprehension and the pedagogy of teaching a second language.",
             ["Unseen passages and grammar", "Principles of teaching English as a second language", "Role of listening and speaking",
              "Teaching-learning materials and multilingual classrooms", "Assessment of language skills"],
             "The comprehension part is easier than Language I. Most marks come from pedagogy, which repeats a small set of ideas."),
}

HOME_FAQ = [
    ("Are these real CTET previous year questions?", "Yes. Every question is from an official CBSE CTET question paper published on ctet.nic.in, from December 2018 to March 2026, including 41 computer-based shift papers of the December 2022 exam."),
    ("Where do the answers come from?", "From CBSE's final answer key, which is published after candidates' objections are settled. When CBSE accepted more than one option, we show all of them."),
    ("Is PYQ Karo free? Do I need to log in?", "It is completely free and needs no login. Your score, bookmarks and the place where you stopped are saved in your own browser."),
    ("How many questions are there in CTET?", "Each CTET paper has 150 multiple-choice questions worth one mark each, to be done in 2 hours 30 minutes. There is no negative marking."),
    ("What is the CTET pass mark?", "60% (90 out of 150) for general candidates. Many states and schools give a relaxation to reserved categories, usually to 55%."),
    ("Is the Hindi version available?", "Yes, for the December 2022 computer-based papers, where CBSE printed every question in Hindi too. Open the हिंदी section from the menu. Hindi for the other years is being added."),
]


def setlabel(s):
    return f"{s} shift (computer-based test)" if s in ("Morning", "Evening") else f"Set {s}"


def clip(t, n):
    """Cut text at a word boundary to at most n characters."""
    t = re.sub(r"\s+", " ", t or "").strip()
    if len(t) <= n:
        return t
    return t[:n - 1].rsplit(" ", 1)[0].rstrip(" ,;:–-") + "…"


def esc(t):
    return html.escape(t or "", quote=True)


def fdate(d, fmt="%d %b %Y"):
    return date.fromisoformat(d).strftime(fmt).lstrip("0")


def para(t, underline=None):
    """Keep the line breaks of statements/lists, join wrapped prose lines.
    underline: the word that is underlined in the paper (its last occurrence in the text)."""
    out = "<br>".join(esc(l) for l in appdata.flow(t).split("\n"))
    if underline:
        a, word, b = out.rpartition(esc(underline))
        if not word:
            raise SystemExit(f"underlined word {underline!r} is not in: {t}")
        out = f"{a}<u>{word}</u>{b}"
    return out


def passage(t, k=0):
    """The passage or poem of a question, laid out the same way as on the practice page. k: how many questions after it belong to it."""
    p = appdata.passage(t)
    if not p:
        return ""
    poem = "v" in p
    lines = p["p"].split("\n")
    inner = "<br>".join(esc(l) for l in lines) if poem else "".join(f"<p>{esc(l)}</p>" for l in lines)
    head = "Read the poem and answer the question." if poem else "Read the passage and answer the question."
    return f'<details class="passage"{f" data-k={chr(34)}{k}{chr(34)}" if k else ""} open><summary>{head}</summary><div class="ptext{" poem" if poem else ""}">{inner}</div></details>'


def subject_of(q):
    if q["part"] == "I":
        return "cdp"
    if q["part"] == "II":
        return "maths" if q["paper"] == "P1" or q["qno"] <= 60 else "science"
    if q["part"] == "III":
        return "evs" if q["paper"] == "P1" else "sst"
    return "eng1" if q["part"] == "IV" else "eng2"


def qslug(q):
    sec = "-sst" if q["part"] == "III" and q["paper"] == "P2" else ""
    return f"ctet-{q['date']}-{PAPERS[q['paper']]['slug']}{sec}-q{q['qno']}"


def held(session, d):
    """Date for headings. Some exams were held in a later month than the session they belong to
    (Feb 2026 session on 1 March 2026, Dec 2022 session in January and February 2023): name both."""
    if fdate(d, "%b %Y") == session:
        return fdate(d, "%d %B %Y")
    return f"{session} session, held {fdate(d, '%d %B %Y')}"


def held_hi(session, d):
    if fdate(d, "%b %Y") == session:
        return fdate_hi(d)
    mon = MONTH_HI[[date(2000, m, 1).strftime("%b") for m in range(1, 13)].index(session[:3])]
    return f"{mon} {session[4:]} सत्र, परीक्षा {fdate_hi(d)}"


def exam_label(q):
    return f"CTET {held(q['session'], q['date']) if fdate(q['date'], '%b %Y') != q['session'] else fdate(q['date'])}" + (f" {q['set']}" if q["set"] in ("Morning", "Evening") else "")


# ---------------------------------------------------------------- page shell
def ld_script(obj):
    return f'<script type="application/ld+json">{json.dumps(obj, ensure_ascii=False)}</script>'


def breadcrumb_ld(crumbs):
    return {"@context": "https://schema.org", "@type": "BreadcrumbList",
            "itemListElement": [{"@type": "ListItem", "position": i + 1, "name": n, "item": BASE_URL + u}
                                for i, (n, u) in enumerate(crumbs)]}


def crumbs_html(crumbs, up):
    parts = [f'<a href="{up}{u}">{esc(n)}</a>' for n, u in crumbs[:-1]] + [f"<span>{esc(crumbs[-1][0])}</span>"]
    return '<nav class="crumbs" aria-label="Breadcrumb">' + ' <i>›</i> '.join(parts) + "</nav>"


ICON = {
    "home": '<path d="m3 11 9-8 9 8v9a1 1 0 0 1-1 1h-5v-7H9v7H4a1 1 0 0 1-1-1z"/>',
    "topics": '<path d="M4 6h16M4 12h11M4 18h6"/>',
    "papers": '<path d="M6 3h8l4 4v14H6zM14 3v4h4M9 12h6M9 16h6"/>',
    "revise": '<path d="M4 12a8 8 0 1 0 3-6.2M4 4v5h5"/>',
    "find": '<circle cx="11" cy="11" r="6.5"/><path d="m16 16 5 5"/>',
    "go": '<path d="m9 5 7 7-7 7"/>',
}
NAV = {"en": ["Home", "Topics", "Papers", "Revise"], "hi": ["होम", "टॉपिक", "पेपर", "दोहराएँ"]}


def icon(n):
    return f'<svg class="i" viewBox="0 0 24 24" aria-hidden="true">{ICON[n]}</svg>'


def vh(t):
    """Words that only a screen reader and a search engine get, where two links would otherwise read the same."""
    return f'<span class="vh">{esc(t)}</span>'


def practice_url(up, lang, view):
    """Address of a view of the practice page, e.g. practice/#topics."""
    return f"{up}practice/{'?l=hi' if lang == 'hi' else ''}#{view}"


def nav_links(up, lang, path):
    """(key, address, label, is it this page) of the four main places. assets/app.js draws the same menu."""
    here = ("home" if path in ("index.html", "hi/") else "topics" if path.endswith("/weightage/") else "papers" if path.endswith("/year-wise/")
            else "revise" if path == "bookmarks/" else "")
    # Topics and Papers lead to real list pages, which search engines and visitors without JavaScript can open.
    # assets/quiz.js turns a tap into the same place on the practice page (data-go).
    n = "2" if "paper-2" in path else "1"
    real = [f"{up}hi/#paper-{n}", f"{up}hi/#papers"] if lang == "hi" else [f"{up}ctet/paper-{n}/subject-wise/", f"{up}ctet/paper-{n}/year-wise/"]
    urls = [(up + "hi/" if lang == "hi" else up) or "./"] + real + [practice_url(up, lang, "revise")]
    return [(k, u, n, k == here) for k, u, n in zip(("home", "topics", "papers", "revise"), urls, NAV[lang])]


def go_attr(k):
    return f' data-go="{k}"' if k in ("topics", "papers") else ""


def header_html(up, lang, path, alts):
    other = dict(alts or []).get("en" if lang == "hi" else "hi")
    if other is None:
        other = "" if lang == "hi" else "hi/"
    links = "".join(f'<a href="{u}"{go_attr(k)}{" aria-current=page" if cur else ""}>{n}</a>' for k, u, n, cur in nav_links(up, lang, path))
    sw = (f'<a class="tb" href="{(up + other) or "./"}" lang="en" data-l="0">EN</a>' if lang == "hi"
          else f'<a class="tb" href="{up + other}" lang="hi" data-l="1">हिंदी</a>')
    return (f'<header class="top"><div class="wrap"><a class="logo" href="{nav_links(up, lang, path)[0][1]}">PYQ<i>Karo</i></a><nav>{links}</nav>'
            f'<a class="tb" href="{up}search/" aria-label="{"खोजें" if lang == "hi" else "Search"}">{icon("find")}</a>{sw}</div></header>')


def tabs_html(up, lang, path):
    """The same four places as a bar at the bottom of a phone screen."""
    return ('<nav class="tabs">' + "".join(f'<a href="{u}"{go_attr(k)}{" aria-current=page" if cur else ""}>{icon(k)}{n}</a>'
                                            for k, u, n, cur in nav_links(up, lang, path)) + "</nav>")


def footer_html(up, lang):
    if lang == "hi":
        cols = FOOT_HI.format(up=up)
    else:
        def subs(p):
            s = PAPERS[p]["slug"]
            return (f'<div><b>CTET {PAPERS[p]["short"]}</b><a href="{up}ctet/{s}/subject-wise/">Subject wise{vh(" questions, " + PAPERS[p]["short"])}</a><a href="{up}ctet/{s}/year-wise/">Year wise{vh(" papers, " + PAPERS[p]["short"])}</a>'
                    f'<a href="{up}ctet/{s}/weightage/">Topic-wise weightage{vh(", " + PAPERS[p]["short"])}</a>'
                    + "".join(f'<a href="{up}ctet/{s}/{SUBJECTS[k][0]}/">{esc(SUBJECTS[k][1])}{vh(" questions, " + PAPERS[p]["short"])}</a>' for k in PAPER_SUBJECTS[p]) + "</div>")
        cols = (f'<div class="fcols"><div><b>PYQ Karo</b><p>Free CTET previous year questions with CBSE\'s official answers. No login.</p></div>{subs("P1")}{subs("P2")}'
                f'<div><b>More</b><a href="{up}about/">How we check answers</a><a href="{up}bookmarks/">My bookmarks</a><a href="{up}search/">Search</a>'
                f'<a href="{up}hi/" lang="hi">हिंदी में</a><a href="{up}contact/">Contact and error reports</a>'
                f'<a href="{up}privacy/">Privacy</a></div></div>')
    fine = ("प्रश्न CBSE के आधिकारिक CTET पेपर से हैं और उत्तर CBSE की अंतिम उत्तर कुंजी से। PYQ Karo का CBSE से कोई संबंध नहीं है।" if lang == "hi"
            else "Questions are from official CBSE CTET papers. Answers follow CBSE's final answer key. PYQ Karo is not affiliated with CBSE.")
    return f'<footer class="foot"><div class="wrap">\n{cols}\n<p class="fine">{fine}</p>\n</div></footer>'


SHRINK = [f" | {SITE}", " (2018–2026)", " with Answer Key", " Question Paper", ", उत्तर कुंजी सहित", ", उत्तर सहित", " प्रश्न पत्र", " Previous Year Questions", " with Answers"]


def short_title(title, limit=60):
    """Keep titles within limit characters by dropping filler phrases, then the fallback subject label."""
    for ph in SHRINK:
        if len(title) <= limit:
            break
        title = title.replace(ph, "", 1)
    if len(title) > limit:
        title = title.replace("Child Development & Pedagogy –", "CDP –", 1).replace("बाल विकास एवं शिक्षाशास्त्र", "बाल विकास", 1)
    return title


def page(title, desc, body, path, crumbs=None, extra_ld=(), og_type="website", image="og-home.png", robots_override=None, lang="en", alts=None, head="", foot="", title_max=60):
    """path: output path relative to the site root, ending in '/' for a directory page.
    title_max: a longer title loses filler words; question and paper pages pass a higher limit."""
    depth = path.count("/")
    up = BASE_PATH if path == "404.html" else "../" * depth    # the 404 page is shown at any address, however deep
    if NOINDEX:
        robots = '<meta name="robots" content="noindex, nofollow">'
    elif robots_override:
        robots = f'<meta name="robots" content="{robots_override}">'
    else:
        robots = '<meta name="robots" content="index, follow, max-snippet:-1, max-image-preview:large">'
    url = BASE_URL + ("" if path == "index.html" else path)
    title = short_title(title, title_max)
    desc = clip(desc, 160)
    lds = [breadcrumb_ld(crumbs)] if crumbs else []
    alt_links = "".join(f'<link rel="alternate" hreflang="{h}" href="{esc(BASE_URL + a)}">' for h, a in (alts or []))
    lds += list(extra_ld)
    return f"""<!DOCTYPE html>
<html lang="{lang}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
{robots}
<link rel="canonical" href="{esc(url)}">
{alt_links}
<meta property="og:site_name" content="{SITE}">
<meta property="og:type" content="{og_type}">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{esc(url)}">
<meta property="og:locale" content="{'hi_IN' if lang == 'hi' else 'en_IN'}">
<meta property="og:image" content="{BASE_URL}assets/og/{image}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="{esc(title)}">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:image" content="{BASE_URL}assets/og/{image}">
<meta name="theme-color" content="#2f2e96">
<link rel="stylesheet" href="{up}assets/style.css?v={VER['style.css']}">
<link rel="icon" href="{up}favicon.ico" sizes="48x48">
<link rel="icon" href="{up}assets/icon-96.png" sizes="96x96" type="image/png">
<link rel="icon" href="{up}assets/favicon.svg" sizes="any" type="image/svg+xml">
<link rel="apple-touch-icon" href="{up}assets/icon-180.png">
<link rel="manifest" href="{up}site.webmanifest">
{''.join(ld_script(x) for x in lds)}{head}
</head>
<body data-base="{BASE_PATH}" data-v="{VER['data']}">
{header_html(up, lang, path, alts)}
<main class="wrap">
{crumbs_html(crumbs, up) if crumbs else ''}
{body}
</main>
{footer_html(up, lang)}
{tabs_html(up, lang, path)}
<script src="{up}assets/quiz.js?v={VER['quiz.js']}"></script>{foot}
{ANALYTICS}
</body>
</html>
"""


FOOT_HI = ('<div class="fcols"><div><b>PYQ Karo</b><p>CTET के पिछले वर्ष के प्रश्न, CBSE की आधिकारिक उत्तर कुंजी के साथ। मुफ़्त, बिना लॉगिन।</p></div>'
           '<div><b>हिंदी</b><a href="{up}hi/">हिंदी होम</a><a href="{up}hi/#papers">वर्षवार पेपर</a></div>'
           '<div><b>English</b><a href="{up}" lang="en" data-l="0">English home</a><a href="{up}about/">How we check answers</a>'
           '<a href="{up}contact/" lang="en">Contact</a><a href="{up}privacy/" lang="en">Privacy</a></div></div>')


# ---------------------------------------------------------------- quiz pages
def qblock(q, n, up, show_link=True, lang="en", no=None):
    no = no or n  # number shown on the card; n is the position used for anchors
    if lang == "hi":
        return qblock_hi(q, n, up, show_link, no)
    opts = "".join(
        f'<li><button class="opt" data-n="{k + 1}"><b>{k + 1}</b><span>{esc(o)}</span></button></li>'
        for k, o in enumerate(q["options"]))
    ans = ",".join(str(a) for a in q["answer"])
    badge = ('<span class="chip ok" title="CBSE\'s final key and our independent solve agree">✓ Verified</span>'
             if q["status"] == "verified" else "")
    ex = EXPL.get(qslug(q))
    expl = f'<div class="expl"><b>Explanation</b><p>{esc(ex)}</p></div>' if ex else ""
    multi = ('<p class="note">CBSE accepted more than one option for this question.</p>' if len(q["answer"]) > 1 else "")
    if qslug(q) in DOUBTS:
        multi += '<p class="note">Our own check does not fully agree with CBSE\'s key here. We show the official answer; this question is under review.</p>'
    qurl = f"{up}ctet/q/{qslug(q)}/"
    label = f'<a href="{qurl}">Q{no}</a>' if show_link else f"Q{no}"
    src = f"{exam_label(q)} · {PAPERS[q['paper']]['short']} Q{q['qno']}"
    snippet = re.sub(r"\s+", " ", q["question"])[:110]
    return f"""<article class="q" id="q{n}" data-n="{n}" data-no="{no}" data-id="{qslug(q)}" data-ans="{ans}" data-url="{BASE_PATH}ctet/q/{qslug(q)}/" data-src="{esc(src)}" data-t="{esc(snippet)}">
<div class="qhead"><span class="qno">{label}</span><span class="chip">{esc(src)}</span><span class="chip sub">{esc(SUBJECTS[subject_of(q)][1])}</span>{badge}<button class="star" title="Bookmark" aria-label="Bookmark">☆</button></div>
<div class="qtext">{para(q['question'], q.get('underline'))}</div>
<ol class="opts">{opts}</ol>
<div class="result" hidden></div>
<div class="answer" hidden>Correct answer: <b>Option {' or '.join(str(a) for a in q['answer'])}</b>{multi}
<p class="keysrc">Source: CBSE final answer key{', also verified by an independent solve' if q['status'] == 'verified' else ''}.</p>{expl}</div>
</article>"""


def exam_label_hi(q):
    return f"CTET {held_hi(q['session'], q['date'])}" + (f" {SHIFT_HI[q['set']]}" if q["set"] in SHIFT_HI else "")


def qblock_hi(q, n, up, show_link=True, no=None):
    no = no or n
    h = HIQ[qslug(q)]
    opts = "".join(f'<li><button class="opt" data-n="{k + 1}"><b>{k + 1}</b><span>{esc(o)}</span></button></li>' for k, o in enumerate(h["options"]))
    ans = ",".join(str(a) for a in q["answer"])
    ex, ex_hi = EXPL.get(qslug(q)), EXPL_HI.get(qslug(q))
    if ex_hi:
        expl = f'<div class="expl"><b>व्याख्या</b><p>{esc(ex_hi)}</p></div>'
    else:
        expl = f'<div class="expl"><b>व्याख्या (अंग्रेज़ी में)</b><p lang="en">{esc(ex)}</p></div>' if ex else ""
    multi = '<p class="note">CBSE ने इस प्रश्न के लिए एक से अधिक विकल्प सही माने हैं।</p>' if len(q["answer"]) > 1 else ""
    if qslug(q) in DOUBTS:
        multi += '<p class="note">हमारी जाँच CBSE की उत्तर कुंजी से पूरी तरह सहमत नहीं है। यहाँ आधिकारिक उत्तर दिखाया गया है; यह प्रश्न समीक्षा में है।</p>'
    qurl = f"{up}hi/q/{qslug(q)}/"
    label = f'<a href="{qurl}">प्र.{no}</a>' if show_link else f"प्र.{no}"
    src = f"{exam_label_hi(q)} · {PAPER_HI[q['paper']]} प्र.{q['qno']}"
    snippet = re.sub(r"\s+", " ", h["question"])[:110]
    return f"""<article class="q" id="q{n}" data-n="{n}" data-no="{no}" data-id="{qslug(q)}" data-ans="{ans}" data-url="{BASE_PATH}hi/q/{qslug(q)}/" data-src="{esc(src)}" data-t="{esc(snippet)}">
<div class="qhead"><span class="qno">{label}</span><span class="chip">{esc(src)}</span><span class="chip sub">{esc(SUBJ_HI[subject_of(q)])}</span><button class="star" title="बुकमार्क" aria-label="बुकमार्क">☆</button></div>
<div class="qtext">{para(h['question'])}</div>
<ol class="opts">{opts}</ol>
<div class="result" hidden></div>
<div class="qfoot"><a class="enlink" href="{up}ctet/q/{qslug(q)}/" lang="en">English</a></div>
<div class="answer" hidden>सही उत्तर: <b>विकल्प {' या '.join(str(a) for a in q['answer'])}</b>{multi}
<p class="keysrc">स्रोत: CBSE की अंतिम उत्तर कुंजी।</p>{expl}</div>
</article>"""


def flashcard(subject, question, answers, joiner, explanation):
    """Quiz fields for Google's Education Q&A result, which only accepts the "Flashcard" question type.
    https://developers.google.com/search/docs/appearance/structured-data/education-qa"""
    ans = {"@type": "Answer", "text": joiner.join(answers)}
    if explanation:
        ans["answerExplanation"] = {"@type": "Comment", "text": explanation}
    return {"about": {"@type": "Thing", "name": subject}, "educationalLevel": "CTET",
            "educationalAlignment": [{"@type": "AlignmentObject", "alignmentType": "educationalSubject", "targetName": subject}],
            "hasPart": [{"@type": "Question", "eduQuestionType": "Flashcard", "text": question, "acceptedAnswer": ans}]}


def next_btn(q, prefix, label):
    """Button to the next question of the same paper; empty on the paper's last question."""
    return f'<a class="pbtn pri nextq" rel="next" href="{prefix}{qslug(q)}/">{label} →</a>' if q else ""


def page_path(base, p):
    return base + ("" if p == 1 else f"page-{p}/")


def span(nums):
    """'1–25', or '85–90, 31–49' where Paper 2 starts its second stream and the numbers go back to 31."""
    runs = [[nums[0], nums[0]]]
    for x in nums[1:]:
        if x > runs[-1][1]:
            runs[-1][1] = x
        else:
            runs.append([x, x])
    return ", ".join(f"{a}–{b}" for a, b in runs)


def one_by_one(up, lang, view, label=None, test=None):
    """Orange button from a list page to the same questions on the practice page. Left out of the lastmod hash."""
    label = label or ("एक-एक करके अभ्यास करें" if lang == "hi" else "Practise one by one")
    t = f'<a class="big g" href="{practice_url(up, lang, test)}">{"समय के साथ टेस्ट" if lang == "hi" else "Timed test"}</a>' if test else ""
    return f'<p class="onecta"><a class="big" href="{practice_url(up, lang, view)}">{label}</a>{t}</p>'


def set_view(set_id):
    """'P1-cdp' -> ('sub/1/cdp', None); '2026-03-01-paper-1' -> ('paper/1/2026-03-01', 'test/1/2026-03-01')."""
    sid = set_id[3:] if set_id.startswith("hi-") else set_id
    m = re.fullmatch(r"P(\d)-(\w+)-topic-(\w+)", sid)
    if m:
        return f"topic/{m[1]}/{m[2]}/{m[3]}", None
    m = re.fullmatch(r"([0-9-]{10})-paper-(\d)", sid)
    return (f"paper/{m[2]}/{m[1]}", f"test/{m[2]}/{m[1]}") if m else (f"sub/{sid[1]}/{sid[3:]}", None)


def quiz_set(set_id, base, h1, title, desc, crumbs, qs, intro="", tail="", extra_ld=(), lang="en", alts=None, real_no=False, title_max=60):
    """Write a paginated quiz for questions qs under directory base (e.g. 'ctet/paper-1/mathematics/').
    Returns {qid: (page_path, n)} so single-question pages can link back.
    real_no: show each question's number in the exam booklet instead of its position in the set
    (the #q anchors stay positions, because Paper 2 uses Q31-90 twice)."""
    no = [q["qno"] if real_no else i + 1 for i, q in enumerate(qs)]
    pages = max(1, -(-len(qs) // PER_PAGE))
    where = {}
    written = []
    for p in range(1, pages + 1):
        path = page_path(base, p)
        up = "../" * path.count("/")
        chunk = qs[(p - 1) * PER_PAGE: p * PER_PAGE]
        first = (p - 1) * PER_PAGE + 1
        blocks, last_ctx = [], None
        for i, q in enumerate(chunk):
            n = first + i
            where[qslug(q)] = (path, n)
            if q["context"] and q["context"] != last_ctx:
                blocks.append(passage(q["context"], next((j for j, x in enumerate(chunk[i:]) if x["context"] != q["context"]), len(chunk) - i)))
            last_ctx = q["context"]
            blocks.append(qblock(q, n, up, lang=lang, no=no[n - 1]))
        palette = "".join(f'<a href="#q{first + i}" data-p="{first + i}">{no[first + i - 1]}</a>' for i in range(len(chunk)))
        ranges = "".join(
            f'<a class="{"cur" if k == p else ""}" href="{up}{page_path(base, k)}">{span(no[(k - 1) * PER_PAGE: k * PER_PAGE])}</a>'
            for k in range(1, pages + 1))
        T = UI_HI if lang == "hi" else UI_EN
        prev_l = f'<a class="pbtn" rel="prev" href="{up}{page_path(base, p - 1)}">{T["prev"]}</a>' if p > 1 else f'<span class="pbtn off">{T["prev"]}</span>'
        next_l = f'<a class="pbtn pri" rel="next" href="{up}{page_path(base, p + 1)}">{T["next"]}</a>' if p < pages else f'<span class="pbtn off">{T["next"]}</span>'
        count = (f'{T["qs"]} {span(no[first - 1: first - 1 + len(chunk)])} · {T["total"].format(len(qs))}' if real_no
                 else f'{T["qs"]} {first}–{first + len(chunk) - 1} / {len(qs)}')
        nos = f' data-nos="{",".join(map(str, no))}"' if real_no else ""
        ptitle = title if p == 1 else f"{title} – {T['page']} {p}"
        body = f"""<div class="quizlayout" data-set="{esc(set_id)}" data-total="{len(qs)}" data-title="{esc(h1)}" data-page="{p}">
<div class="qmain">
<div class="qtop"><h1>{esc(h1 if p == 1 else f"{h1} – {T['page']} {p}")}</h1>
<p class="meta">{count} · <span class="setscore">{T["score"]}: 0 / 0</span></p>
<div class="bar"><i style="width:{round(100 * (first + len(chunk) - 1) / len(qs))}%"></i></div></div>
{one_by_one(up, lang, set_view(set_id)[0], test=set_view(set_id)[1]) if p == 1 else ''}{intro if p == 1 else ''}
{''.join(blocks)}
<nav class="pager">{prev_l}<span>{T["page"]} {p} / {pages}</span>{next_l}</nav>
</div>
<aside class="palette"><div class="pbox"><h2>{T["palette"]}</h2>
<form class="jump"{nos}><input type="number" min="1" max="{max(no)}" placeholder="{T["jump"]} (1–{max(no)})" aria-label="{T["jump"]}"><button>{T["go"]}</button></form>
<p class="muted">{T["onpage"]}</p><div class="pgrid">{palette}</div>
<p class="legend"><i class="lr"></i>{T["right"]} <i class="lw"></i>{T["wrong"]} <i class="lb"></i>{T["bm"]}</p>
<p class="muted">{T["allpages"]}</p><div class="rgrid">{ranges}</div></div></aside>
</div>
{tail if p == 1 else ''}"""
        written.append(path)
        img = OGIMG.get(base, f"og-{base.split('-', 3)[-1].strip('/') if re.match(r'ctet/\d', base) else 'home'}.png")
        pdesc = desc if p == 1 else (f"पेज {p} / {pages}: प्रश्न {first}–{first + len(chunk) - 1} / {len(qs)}। {desc}" if lang == "hi"
                                     else f"Page {p} of {pages}: questions {first}–{first + len(chunk) - 1} of {len(qs)}. {desc}")
        write(path + "index.html", page(ptitle, pdesc, body, path, crumbs if p == 1 else crumbs + [(f"{T['page']} {p}", path)],
                                         extra_ld if p == 1 else (), image=img, lang=lang, alts=alts if p == 1 else None, title_max=title_max + (9 if p > 1 else 0)))
    # page_path -> jump table for the "Jump to Q" box
    return where, written


def pdf_page(qs, pslug, session, d, paper, setc, crumbs):
    """One page with the whole paper and CBSE's answer key, made to be printed or saved as a PDF."""
    path = f"ctet/{pslug}/pdf/"
    pname = PAPERS[paper]["short"]
    shift = f", {setc} shift" if setc in ("Morning", "Evening") else ""
    blocks, last_ctx, cur_sub = [], None, None
    for q in qs:
        k = subject_of(q)
        if k != cur_sub:
            cur_sub = k
            blocks.append(f'<h2 class="pdfsec">{esc(SUBJECTS[k][1])}</h2>')
        if q["context"] and q["context"] != last_ctx:
            blocks.append(passage(q["context"]))
        last_ctx = q["context"]
        opts = "".join(f"<li>{esc(o)}</li>" for o in q["options"])
        blocks.append(f'<div class="pdfq"><p><b>Q{q["qno"]}.</b> {para(q["question"], q.get("underline"))}</p><ol>{opts}</ol></div>')
    key, cur_sub = [], None
    for q in qs:
        k = subject_of(q)
        if k != cur_sub:
            if cur_sub is not None:
                key.append("</div>")
            cur_sub = k
            key.append(f'<h3>{esc(SUBJECTS[k][1])}</h3><div class="akey">')
        key.append(f'<span>Q{q["qno"]}: <b>{" or ".join(str(a) for a in q["answer"])}</b></span>')
    key.append("</div>")
    h1 = f"CTET {session} {pname} Question Paper PDF with Answer Key"
    title = (f"CTET {pname} {fdate(d)} {setc} Shift PDF with Answer Key" if shift
             else f"CTET {pname} {fdate(d)} Question Paper PDF + Answer Key")
    desc = (f"Download the CTET {session} {PAPERS[paper]['name']} question paper held on {fdate(d, '%d %B %Y')}{shift} as a PDF: "
            f"{len(qs)} questions with CBSE's official answer key. Free, no login.")
    body = f"""<h1>{esc(h1)}</h1>
<p class="lead">{esc(setlabel(setc))}, English version, held on {fdate(d, '%d %B %Y')}{shift}. This page has the {len(qs)} questions of this paper that are on PYQ Karo, with CBSE's official answer key at the end. Questions with figures or unclear text are held back.</p>
<p class="noprint"><button class="printbtn" onclick="window.print()">⬇ Save as PDF</button> <a href="../">Practise this paper online</a> and see each answer with its explanation.</p>
<p class="muted noprint">In the print window, choose "Save as PDF". On iPhone, tap Share, then Print, and save from there.</p>
{''.join(blocks)}
<section class="pdfkey"><h2>Answer key (CBSE final key)</h2>{''.join(key)}</section>
<p class="muted">Source: CBSE CTET {esc(held(session, d))}, {esc(PAPERS[paper]['name'])}. Practise online at PYQ Karo.</p>"""
    write(path + "index.html", page(title, desc, body, path, crumbs + [("PDF", path)]))
    return path


UI_EN = {"prev": "← Previous", "next": "Next page →", "page": "Page", "qs": "Questions", "score": "Score", "palette": "Question palette",
         "jump": "Jump to Q", "total": "{} in this paper", "go": "Go", "onpage": "On this page", "right": "Correct", "wrong": "Wrong", "bm": "Bookmarked", "allpages": "All pages"}
UI_HI = {"prev": "← पिछला", "next": "अगला पेज →", "page": "पेज", "qs": "प्रश्न", "score": "स्कोर", "palette": "प्रश्न सूची",
         "jump": "प्रश्न पर जाएँ", "total": "इस पेपर में {}", "go": "जाएँ", "onpage": "इस पेज पर", "right": "सही", "wrong": "गलत", "bm": "बुकमार्क", "allpages": "सभी पेज"}


def faq_html(faqs):
    return "".join(f"<details class=\"faq\"><summary>{esc(q)}</summary><p>{esc(a)}</p></details>" for q, a in faqs)


def faq_ld(faqs):
    return {"@context": "https://schema.org", "@type": "FAQPage",
            "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faqs]}


LASTMOD_FILE = os.path.join(ROOT, "tools", "lastmod.json")
LASTMOD_OLD = json.load(open(LASTMOD_FILE)) if os.path.exists(LASTMOD_FILE) else {}
LASTMOD = {}  # page url -> [content hash, date it last changed]


def content_hash(text):
    """Hash of what a page says. Everything that is the same on every page (menu, footer, tab bar, visitor counter, asset links,
    the button to the practice page) is left out, so changing it does not re-date every page in the sitemap."""
    for rx in (r'<header class="top">.*?</header>', r'<footer class="foot">.*?</footer>', r'<nav class="tabs">.*?</nav>', r'<p class="onecta">.*?</p>',
               r'<script (?:type=\'module\' )?src=[^>]*></script>', r'<!--.*?-->', r'<link rel="(?:stylesheet|icon|apple-touch-icon|preload|manifest)"[^>]*>',
               r'<meta name="theme-color"[^>]*>', r'data-v="[0-9a-f]+"', r' data-k="\d+"'):
        text = re.sub(rx, "", text, flags=re.S)
    return hashlib.sha1(re.sub(r"\s+", " ", text).encode("utf-8")).hexdigest()[:12]


def write(path, text):
    if path.endswith(".html") and path != "404.html":
        # A page keeps its old date until its content changes, so the sitemap and dateModified stay honest.
        key = path[:-len("index.html")] if path.endswith("index.html") else path
        h = content_hash(text)
        old = LASTMOD_OLD.get(key)
        day = old[1] if old and old[0] == h else BUILD_DAY
        LASTMOD[key] = [h, day]
        text = text.replace("__LASTMOD__", day)
    full = os.path.join(OUT, path)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    open(full, "w", encoding="utf-8").write(text)


def search_box(ph, filter_cards=False):
    cls = "sbox filter" if filter_cards else "sbox"
    return (f'<form class="search" action="{BASE_PATH}search/" method="get" role="search">'
            f'<input type="search" name="q" class="{cls}" placeholder="{esc(ph)}" aria-label="Search questions, subjects and papers" autocomplete="off">'
            f'<button type="submit" aria-label="Search">Search</button><div class="sres" hidden></div></form>')


RESUME = '<div class="resume" hidden><div><b>Continue practice</b><span></span></div><a class="btn light" href="#">Resume →</a></div>'


# ---------------------------------------------------------------- topic-wise weightage
def topic_slug(name):
    return re.sub(r"[^a-z0-9]+", "-", re.sub(r"\(.*?\)|[’']", "", name).lower()).strip("-")


TOPIC_PAGES = set()    # (paper, subject, code) that have a page of their own


def topic_link(up, paper, k, t, name, text=None):
    """Link to a topic. The address is the topic's list page; a plain tap opens the topic on the practice page (data-go in quiz.js).
    up: the way to ctet/<paper>/"""
    if (paper, k, t) not in TOPIC_PAGES:
        return f'<a href="{practice_url("../../" + up, "en", f"topic/{paper[1]}/{k}/{t}")}">{esc(text or name)}</a>'
    return f'<a href="{up}{SUBJECTS[k][0]}/{topic_slug(name)}/" data-go="topic/{paper[1]}/{k}/{t}">{esc(text or name)}</a>'


def weight_table(w, caption, link, rows=None, tags=None):
    """Topics with average marks, longest bar first. link(code, name): link to practise a topic;
    rows: subset to show; tags: {(code, name): subject label}."""
    rows = rows or w["rows"]
    top = max(m for _, _, m, _ in rows)
    trs = "".join(
        f'<tr><th scope="row">{link(t, name)}{f"<small>{esc(tags[(t, name)])}</small>" if tags else ""}'
        f'<i class="wbar" style="width:{100 * m / top:.0f}%"></i></th><td>{m:.1f}</td><td class="rec">{r:.1f}</td></tr>'
        for t, name, m, r in rows)
    return (f'<table class="wt"><caption>{esc(caption)}</caption><thead><tr><th scope="col">Topic</th><th scope="col">All papers</th>'
            f'<th scope="col">2024–26</th></tr></thead><tbody>{trs}</tbody></table>')


def content_split(weights, paper, k):
    """(content marks, pedagogy marks) of a subject, or None where the section is not split that way."""
    if k not in weightage.PEDAGOGY:
        return None
    w = weights[(paper, k)]
    ped = sum(m for t, _, m, _ in w["rows"] if t in weightage.PEDAGOGY[k])
    return w["total"] - ped, ped


def weightage_page(paper, weights, npapers):
    s, pname = PAPERS[paper]["slug"], PAPERS[paper]["short"]
    path = f"ctet/{s}/weightage/"
    subs = PAPER_SUBJECTS[paper]
    nrec = max(weights[(paper, k)]["recent"] for k in subs)
    counted = sum(weights[(paper, k)]["counted"] for k in subs)

    def top_list(keys, caption):
        rows, tags, keyof = [], {}, {}
        for k in keys:
            for t, name, m, r in weights[(paper, k)]["rows"]:
                if t != "comp":
                    rows.append((t, name, m, r))
                    keyof[(t, name)] = k
                    tags[(t, name)] = tags.get((t, name)) or SUBJECTS[k][1]
        rows.sort(key=lambda x: -x[2])
        return weight_table(None, caption, lambda t, n: topic_link("../", paper, keyof[(t, n)], t, n), rows[:10], tags)

    langs = ("eng1", "eng2")
    if paper == "P1":
        tops = top_list([k for k in subs if k not in langs], "Top 10 topics of Paper 1 by average marks")
    else:
        tops = (top_list(["cdp", "maths", "science"], "Top 10 topics: Mathematics & Science stream")
                + top_list(["cdp", "sst"], "Top 10 topics: Social Studies stream"))
    blocks = []
    for k in subs:
        w = weights[(paper, k)]
        slug, name, _ = SUBJECTS[k]
        sp = content_split(weights, paper, k)
        split = f" About {sp[0]:.0f} marks are content and {sp[1]:.0f} are pedagogy." if sp else ""
        blocks.append(f'<section class="wsec" id="{slug}"><h2>{esc(name)} <small>{w["total"]} marks</small></h2>'
                      f'<p class="muted">Counted from {w["papers"]} papers, {w["recent"]} of them from 2024–26.{split}</p>'
                      + weight_table(w, "Average marks per paper", lambda t, n, k=k: topic_link("../", paper, k, t, n)) +
                      f'<p><a href="../{slug}/">Practise {esc(name)} questions →</a></p></section>')

    cdp = [f"{n} ({m:.1f})" for _, n, m, _ in weights[(paper, "cdp")]["rows"][:3]]
    ped = [f"{SUBJECTS[k][1]} about {content_split(weights, paper, k)[1]:.0f} of {weights[(paper, k)]['total']}" for k in subs if k in weightage.PEDAGOGY]
    pattern = ("150 marks from 150 questions in five compulsory sections of 30 marks each: Child Development & Pedagogy, Mathematics, Environmental Studies, Language I and Language II."
               if paper == "P1" else
               "150 marks from 150 questions: Child Development & Pedagogy, Language I and Language II carry 30 marks each, and you choose either Mathematics & Science or Social Studies for the other 60.")
    faqs = [
        (f"What is the marks distribution in CTET {pname}?", pattern + " The time is 2 hours 30 minutes."),
        (f"Is there negative marking in CTET {pname}?", "No. Every question carries one mark and nothing is cut for a wrong answer, so attempt all 150."),
        (f"Which CDP topics carry the most marks in CTET {pname}?", f"By average marks per paper: {', '.join(cdp[:2])} and {cdp[2]}. The whole section has 30 marks."),
        (f"How much of CTET {pname} is pedagogy?", f"All 30 marks of CDP and 15 marks in each language, plus a part of the subject sections. In the papers we counted: {'; '.join(ped)}."),
        ("Has the CTET syllabus changed?", "The CTET 2026 information bulletin does not announce any change in the syllabus or the exam pattern. Check the latest bulletin on ctet.nic.in before you start, because CBSE issues a new one for every session."),
        (f"Can I attempt CTET {pname} previous year papers online for free?", f"Yes. All {npapers} {pname} papers on PYQ Karo are free and need no login. Tap an option to see the official answer at once."),
    ]
    jump = " ".join(f'<a href="#{SUBJECTS[k][0]}">{esc(SUBJECTS[k][1])}</a>' for k in subs)
    other = "P2" if paper == "P1" else "P1"
    title = f"CTET {pname} Topic-Wise Weightage 2026 (Marks)"
    body = f"""<h1>CTET {pname} Topic-Wise Weightage</h1>
<p class="lead">Average marks per paper for every topic, counted from {npapers} official CTET {pname} papers (2018–2026). Tap a topic to practise its questions.</p>
<p class="jumps">Subjects: {jump}</p>
{'<p>You attempt either Mathematics and Science or Social Studies, so follow the list for your stream.</p>' if paper == 'P2' else ''}
<div class="wtops">{tops}</div>
{''.join(blocks)}
<section class="seo"><h2>How we counted</h2>
<p>We sorted {counted:,} questions from these papers into topics, including questions with figures that are not on the site yet. For each paper we took a topic's share of its section and converted it to marks, then averaged the papers. “2024–26” is the average of the latest {nrec} papers only.</p>
<p>The sorting was done by software and corrected by hand. In a random check of 315 questions, about 93% were in the right topic, so read small differences, such as 1.0 against 1.3, as equal. CBSE does not publish topic-wise marks, and the next paper can differ. For the languages, only the English sections were counted; the December 2022 papers on this site do not include English as Language II.</p>
<h2>Frequently asked questions</h2>{faq_html(faqs)}
<p class="links"><a href="../../{PAPERS[other]['slug']}/weightage/">CTET {PAPERS[other]['short']} weightage</a> · <a href="../subject-wise/">Subject-wise questions</a> · <a href="../year-wise/">Year-wise papers</a></p></section>"""
    desc = f"CTET {pname} topic-wise and subject-wise weightage: average marks of every topic from {npapers} official papers (2018–2026), with the 2024–26 trend."
    write(path + "index.html", page(title, desc, body, path, [("Home", ""), ("CTET", "ctet/"), (f"{pname} weightage", path)],
                                    [faq_ld(faqs)], image=f"og-{s}.png"))
    return path


def weight_cards(up):
    return ('<div class="pgrid2">' + "".join(
        f'<a class="scard" href="{up}ctet/{PAPERS[p]["slug"]}/weightage/"><i>{p}</i><span><b>{PAPERS[p]["short"]} weightage</b>'
        f'<small>Average marks of every topic, subject wise</small></span><em>→</em></a>' for p in PAPERS) + "</div>")


# ---------------------------------------------------------------- sitemaps, privacy and contact
def sitemap_part(u):
    """Which sitemap a page belongs to. sitemap-main.xml holds the pages to get into Google first."""
    if "/q/" in "/" + u:
        return "questions-hi" if u.startswith("hi/") else "questions"
    if re.search(r"/page-\d+/$", u):    # page 2, 3 ... of a list: reached by links, and every question in them has its own page in the sitemap
        return None
    return "pages" if u.endswith("/pdf/") else "main"


def write_sitemaps(urls, today):
    """sitemap.xml is an index of four files, so Search Console reports each kind of page separately."""
    ns = 'xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"'
    xml = '<?xml version="1.0" encoding="UTF-8"?>\n'
    parts = {k: [] for k in ("main", "pages", "questions", "questions-hi")}
    for u in urls:
        if sitemap_part(u):
            parts[sitemap_part(u)].append((u, LASTMOD.get(u, [0, today])[1]))
    index = ""
    for k, rows in parts.items():
        if rows:
            write(f"sitemap-{k}.xml", f"{xml}<urlset {ns}>\n" + "".join(f"<url><loc>{BASE_URL}{u}</loc><lastmod>{d}</lastmod></url>\n" for u, d in rows) + "</urlset>\n")
            index += f"<sitemap><loc>{BASE_URL}sitemap-{k}.xml</loc><lastmod>{max(d for _, d in rows)}</lastmod></sitemap>\n"
    write("sitemap.xml", f"{xml}<sitemapindex {ns}>\n{index}</sitemapindex>\n")


PRIVACY_DATE = "2027-01-02"    # change it when the text below changes


def info_pages(total):
    """Privacy and contact. The privacy text describes assets/quiz.js, assets/app.js, stats-worker/ and ANALYTICS: change them together."""
    mail = f'<a href="mailto:{CONTACT_EMAIL}">{CONTACT_EMAIL}</a>'
    issue = f'<a href="{REPO}/issues/new?title=Error%20report">error report on GitHub</a>'
    privacy = f"""<h1>Privacy</h1>
<p class="lead">This page is about pyqkaro.in. PYQ Karo has no accounts, no ads and no cookies of its own. We do not ask for your name, email or phone number.</p>
<p lang="hi">संक्षेप में: PYQ Karo पर कोई लॉगिन, विज्ञापन या कुकी नहीं है। आपका स्कोर और बुकमार्क आपके ही ब्राउज़र में रहते हैं। हम केवल यह गिनते हैं कि किसी प्रश्न का कौन-सा विकल्प कितनी बार चुना गया।</p>
<h2>What stays in your browser</h2>
<p>Your answers, score, bookmarks, timed tests, chosen paper, language and text size, and the place where you stopped are saved in your browser's local storage. This record is not sent to us. Your browser also keeps a copy of the pages you have opened, so that they still work when your internet is weak or off. “Clear all my saved data” at the bottom of any question page removes your answers, scores and bookmarks. To remove everything, including your chosen paper and language, clear the data of this site in your browser settings.</p>
<h2>What is sent when you answer</h2>
<p>To show what share of people chose each option, the site sends the question's id and the number of the option you picked to a small counter that runs on Cloudflare. We store only a total for each option. We do not store who answered, an IP address or the time. Answers in a timed test are not sent.</p>
<h2>Visitor count</h2>
<p>We use Cloudflare Web Analytics to see how many people visit, which pages they open, which site they came from, their country, and the type of browser and device. Cloudflare says it uses no cookies or local storage for this and does not fingerprint visitors. More in <a href="https://www.cloudflare.com/web-analytics/" rel="noopener">Cloudflare's own description</a>.</p>
<h2>Companies that run the site</h2>
<p>The pages are hosted on GitHub Pages. GitHub and Cloudflare receive your IP address when your browser asks them for a page or a count, as any web host does, and handle it under their own policies: <a href="https://docs.github.com/en/site-policy/privacy-policies/github-general-privacy-statement" rel="noopener">GitHub's privacy statement</a> and <a href="https://www.cloudflare.com/privacypolicy/" rel="noopener">Cloudflare's privacy policy</a>.</p>
<h2>If you report an error</h2>
<p>Reports are made on GitHub, where your GitHub user name and what you write are public.{f" If you write to {mail}, we use your address only to reply." if CONTACT_EMAIL else ""}</p>
<h2>Changes</h2>
<p>If the site starts to collect anything else, this page will say so first. Last changed on {fdate(PRIVACY_DATE, "%d %B %Y")}. Questions? See <a href="../contact/">contact</a>.</p>"""
    write("privacy/index.html", page(f"Privacy | {SITE}", "What PYQ Karo saves in your browser, what it counts and what it never asks for. No login, no ads, no cookies of its own.",
                                     privacy, "privacy/", [("Home", ""), ("Privacy", "privacy/")]))
    by_mail = f"<h2>By email</h2><p>Write to {mail}. You do not need any account for this.</p>" if CONTACT_EMAIL else ""
    contact = f"""<h1>Contact PYQ Karo</h1>
<p class="lead">Found a wrong answer, a typing mistake or a page that does not work? Tell us, and we will check it against the original paper and CBSE's final key.</p>
{by_mail}<h2>On GitHub</h2>
<p>Open an {issue}. You need a free GitHub account, and your report is public, so leave out personal details.</p>
<h2>What to include</h2>
<ul><li>the link of the question, or the exam date, paper and question number;</li><li>what is wrong, and what you think is right;</li><li>for a page that does not work: your phone or computer and your browser.</li></ul>
<h2>What we cannot help with</h2>
<p>PYQ Karo is an independent practice site with {total:,} questions. It is not CBSE, so we cannot help with CTET forms, admit cards, results or certificates. For those, see <a href="https://ctet.nic.in/" rel="noopener">ctet.nic.in</a>.</p>
<p class="links"><a href="../about/">How we check answers</a> · <a href="../privacy/">Privacy</a></p>"""
    write("contact/index.html", page(f"Contact and error reports | {SITE}", "Report a wrong answer, a typing mistake or a page that does not work on PYQ Karo.",
                                     contact, "contact/", [("Home", ""), ("Contact", "contact/")]))
    return ["privacy/", "contact/"]


# ---------------------------------------------------------------- main
COMPOUND = {"non", "self", "socio", "multi", "uni", "well", "problem", "teaching", "meaning", "number", "resource", "one", "hypothetico",
            "pre", "re", "co", "inter", "intra", "anti", "sub", "over", "under", "high", "low", "long", "short", "child", "learner", "student",
            "teacher", "activity", "age", "two", "three", "first", "second", "third", "cross", "bi", "semi", "auto", "eco", "life", "real", "open"}


def fix_text(t, vocab):
    """Join words split by PDF line-break hyphens ("environ- ment" -> "environment"); keep real compounds ("teaching-learning")."""
    t = appdata.punct(t)
    if not t or not re.search(r"[A-Za-z]-\s", t):
        return t
    def rep(m):
        a, b = m.group(1), m.group(2)
        if b.lower() in ("and", "or", "to", "as"):
            return m.group(0)
        joined = (a + b).lower()
        if joined in vocab and (a.lower() not in vocab or b.lower() not in vocab or a.lower() not in COMPOUND):
            return a + b
        if a.lower() in COMPOUND or (a.lower() in vocab and b.lower() in vocab):
            return a + "-" + b
        return a + b
    return re.sub(r"\b([A-Za-z]{2,})-\s+([a-z]{2,})\b", rep, t)


MARK = re.compile(r"(?:^|\s)(?:\([aA]\)|\(?[iI][).]|\(?1[).](?!\d)|S1\b|A\s*[.:](?!\s?M\b)|(?:Statement|Student|Assertion|Reasoning|Reason)\s*[-–]?\s*(?:\(?(?:I|1|A|a)\)?))\s*[:.–—-]*\s*")
NEXT = re.compile(r"\s*(?:\(?[bB2]\)|\(?(?:II|ii)[).]|\bS2\b|\b[BR]\s*[.:]\s|\b(?:Statement|Student)\s*[-–]?\s*\(?(?:II|2|B)\b|\bReason(?:ing)?\s*(?:\(R\)|[:–—-])|\(R\)).*$")
DANGLE = {"a", "an", "the", "of", "and", "or", "to", "in", "is", "are", "be", "by", "for", "on", "with", "that", "as", "at", "from", "which", "who", "its",
          "their", "his", "her", "was", "were", "has", "have", "had", "if", "but", "than", "into", "this", "these", "those", "it", "not", "will", "can", "would", "should", "may"}


ABOUT = re.compile(r"\b(?:about|regarding|related to|with reference to|in reference to|in relation to|with respect to|in (?:the )?context (?:of|to))\s+(.{4,}?)\s*(?:\band (?:choose|select|identify|mark|state|find|decide)\b.*|[:.?].*)?$", re.I)
ORDERED = "Read|Consider|Study|Examine|Given below|Below (?:are|is)|Following are|There are two"
TITLE_SUBJ = {"cdp": "CDP", "maths": "Maths", "evs": "EVS", "science": "Science", "sst": "Social Studies", "eng1": "English", "eng2": "English"}


def title_phrase(question, n=62):
    """The question itself, in its own words and order, cut to at most n characters for the page title.
    People search for the sentence they remember, so nothing is left out of the middle. Only openings that hundreds of
    questions share are shortened: "Which one of the following" becomes "Which of these", and "Read the following statements ..."
    gives way to the topic it names or to the first statement, marked as a statement because it may be false."""
    t = re.sub(r"\s+", " ", question).strip()
    t = re.sub(r"^(.{0,90}?)\s*\(?\bA\)?\s*(?:and|&)\s*\(?[BR]\b\)?", r"\1", t)    # "Read the statements (A) and (R)"
    m = re.search(r"\b(nearest|same|similar|synonym|opposite|antonym)\b.{0,60}?[‘'\"“]([^‘’'\"“”]{3,30})[’'\"”]", t, re.I)
    if m and "not" not in t[:m.start(2)].lower().split() and re.match(r"(?:choose|select|identify|pick|find|which)\b", t, re.I) and re.search(r"\bword\b", t[:m.start(2)], re.I):
        return f"Word {'opposite in' if m[1].lower() in ('opposite', 'antonym') else 'nearest in'} meaning to ‘{m[2]}’"
    ar = re.search(r"\bAssertion\s*(?:\(?A\)?)?\s*[:.–—-]+\s*(\S.{11,}?)\s*(?:\bReason(?:ing)?\s*(?:\(?R\)?)?\s*[:.–—-]|\(R\)|$)", t)
    a = MARK.search(t)
    stem = t[:a.start()].strip() if a else t
    told = re.match(rf"(?:{ORDERED})\b", stem, re.I) and re.search(r"statement|sentence", stem, re.I)
    about = ABOUT.search(stem) if told else None
    if ar:
        t = "Assertion: " + ar[1]
    elif about and len(about[1].split()) <= 12:
        t = "Statements about " + re.sub(r"\s+(?:carefully|given below)$", "", about[1])
    elif a and (told or len(stem) < 12 or re.match(r"Read\b", stem) and len(stem) < 24):
        first = NEXT.sub("", t[a.end():]).strip(" .,:;–—-")
        label = "In sequence: " if re.search(r"sequence|arrange|order\b", stem, re.I) else "Statement: "
        t = label + first if len(first) >= 12 else t
    elif a:
        t = stem
    t = re.sub(r"\b(which|who)(?: one| ones)?( of| among| amongst)(?: the)? following\b", r"\1\2 these", t, flags=re.I)
    t = re.sub(r"_{2,}", "___", t).strip(" ,:;–—-")
    t = re.sub(r"\s+([?,.])", r"\1", t)
    if len(t) > n:
        words = t[:n - 1].rsplit(" ", 1)[0].split(" ")
        while len(words) > 3 and re.sub(r"\W", "", words[-1]).lower() in DANGLE:
            words.pop()
        t = " ".join(words).rstrip(" .,:;–—-(‘“'\"") + "…"
    elif t.endswith(".") and not t.endswith("..."):
        t = t[:-1]
    return t[:1].upper() + t[1:] if len(t) >= 8 else ""


# ---------------------------------------------------------------- home page top and the practice page (drawn by assets/app.js)
TRY_SLUG = "ctet-2023-01-11-paper-1-q15"    # sample question in the HTML; assets/app.js puts a new one there on every visit
# Before the page is painted: hide the first-visit top for a returning visitor, and take a visitor who chose Hindi to the Hindi home.
# Someone who comes to the English home from another page of the site asked for it, so they get it, and English from then on.
HOME_HEAD = """
<script>try{var o=JSON.parse(localStorage.getItem('pk_app')||'{}'),h=document.documentElement;if(h.lang==='en'&&o.hi===true)location.replace('hi/');if(o.p||localStorage.getItem('pk_last')){h.classList.add('ret');setTimeout(function(){h.classList.remove('ret')},4000)}else if(o.ti!=null){h.classList.add('newq');setTimeout(function(){h.classList.remove('newq')},2500)}}catch(e){}</script>""".replace("@BASE@", BASE_PATH)


def app_script(up):
    return f"""
<script src="{up}assets/app.js?v={VER['app.js']}"></script>"""


def home_top(up, lang, byid, h1, tries):
    """First-visit top of the home page: choose a paper, or try one question. assets/app.js draws the same thing and takes over."""
    hi = lang == "hi"
    q = byid[TRY_SLUG]
    rec = appdata.record(q, TRY_SLUG, EXPL, EXPL_HI, HIQ, DOUBTS)
    text, options = (rec["hq"], rec["ho"]) if hi else (rec["q"], rec["o"])
    card = lambda p, name, who: (f'<a href="{up}{f"hi/#paper-{p}" if hi else f"ctet/paper-{p}/subject-wise/"}" data-a="paper" data-v="{p}"><span><b>{name}</b>{who}</span>{icon("go")}</a>')
    two = (card(1, "पेपर 1", "कक्षा 1 से 5 पढ़ाने के लिए") + card(2, "पेपर 2", "कक्षा 6 से 8 पढ़ाने के लिए") if hi
           else card(1, "Paper 1", "To teach Classes 1 to 5") + card(2, "Paper 2", "To teach Classes 6 to 8"))
    opts = "".join(f'<button type="button" class="o" data-a="pick" data-v="{TRY_SLUG}:{i}"><b>{i}</b><span>{esc(o)}</span></button>' for i, o in enumerate(options, 1))
    data = json.dumps({"k": TRY_SLUG, "s": subject_of(q), "a": "".join(str(a) for a in q["answer"]), **rec}, ensure_ascii=False).replace("</", "<\\/")
    return f"""<section class="hero" id="home"><div class="cols2 new"><div><h1 class="kw">{h1}</h1><h2 class="hh">{"आप किस पेपर की तैयारी कर रहे हैं?" if hi else "Which paper are you preparing for?"}</h2><div class="two">{two}</div>
<p class="hp">{"हम आपकी पसंद याद रखेंगे। कभी भी बदल सकते हैं।" if hi else "We remember your choice. You can change it any time."}</p></div>
<div class="try qz"><div class="body"><p class="mu sm">{"या पहले एक असली प्रश्न आज़माएँ" if hi else "Or try a real question first"}</p><h2>{esc(text)}</h2>{opts}</div><button type="button" class="big g" data-a="more" data-v="">{"दूसरा प्रश्न" if hi else "Another question"}</button></div></div></section>
<script type="application/json" id="tryq" data-n="{tries}">{data}</script>"""


def practice_page():
    body = """<div id="app"><div class="scr"><div class="wrap"><h1 class="h1">Practise CTET questions</h1>
<noscript><p>This page needs JavaScript. You can read every question without it on the <a href="../ctet/">CTET page</a>.</p></noscript></div></div></div>"""
    t = page(f"Practise CTET questions one by one | {SITE}", "Practise CTET previous year questions one at a time, by topic, by subject or as a timed paper, with CBSE's official answers.",
             "@@", "practice/", robots_override="noindex, follow", foot=app_script("../"))
    a, b = t.index('<header class="top">'), t.index("<script src=")
    t = t[:a] + body + "\n" + t[b:]
    t = re.sub(r'<script src="[^"]*quiz\.js[^>]*></script>\n', "", t).replace("<html ", '<html class="full" ')
    write("practice/index.html", t)


# ---------------------------------------------------------------- Hindi section (/hi/)
HI_ONLY = "दिसंबर 2022 सत्र"    # the only exam session with Hindi text so far


def build_hindi(live, partorder, byid, tries):
    """Hindi pages for every question that has Hindi text. Returns the list of page paths written."""
    urls = []
    hq = [q for q in live if qslug(q) in HIQ]
    if not hq:
        return urls
    crumbs0 = [("होम", "hi/")]
    # year-wise papers
    groups = {}
    for q in hq:
        groups.setdefault((q["session"], q["date"], q["paper"], q["set"]), []).append(q)
    next_of = {}  # question -> the one after it in the same paper
    where_y, cards = {}, {"P1": [], "P2": []}
    for (session, d, paper, setc), qs in sorted(groups.items(), key=lambda kv: (kv[0][1], kv[0][2]), reverse=True):
        qs.sort(key=lambda q: (partorder[q["part"]], q["qno"]))
        pslug = f"{d}-{PAPERS[paper]['slug']}"
        base = f"hi/ctet/{pslug}/"
        sh = f", {SHIFT_HI[setc]}" if setc in SHIFT_HI else ""
        h1 = f"CTET {PAPER_HI[paper]} प्रश्न पत्र हिंदी में ({held_hi(session, d)}{sh})"
        title = f"CTET {fdate_hi(d)} {PAPER_HI[paper]} प्रश्न पत्र हिंदी में, उत्तर कुंजी सहित"
        desc = f"CTET {fdate_hi(d)}{sh} {PAPER_HI[paper]} के {len(qs)} प्रश्न हिंदी में हल करें, CBSE की आधिकारिक उत्तर कुंजी के साथ। मुफ़्त, बिना लॉगिन।"
        subj = sorted({subject_of(q) for q in qs}, key=lambda k: list(SUBJECTS).index(k))
        full = sum(1 for q in live if q["date"] == d and q["paper"] == paper)
        intro = (f'<p class="lead">इस पेपर के {full} में से {len(qs)} प्रश्न हिंदी में ({", ".join(SUBJ_HI[k] for k in subj)})। '
                 f'किसी विकल्प पर टैप करें, उत्तर तुरंत दिखेगा। <a href="../../../ctet/{pslug}/" lang="en">English version</a></p>')
        crumbs = crumbs0 + [(f"{fdate_hi(d)} {PAPER_HI[paper]}", base)]
        OGIMG[base] = f"og-{PAPERS[paper]['slug']}.png"
        w, written = quiz_set("hi-" + pslug, base, h1, title, desc, crumbs, qs, intro=intro, lang="hi",
                              alts=[("hi", base), ("en", f"ctet/{pslug}/"), ("x-default", f"ctet/{pslug}/")], real_no=True)
        for a, b in zip(qs, qs[1:]):
            next_of[qslug(a)] = b
        where_y.update(w); urls += written
        cards[paper].append((d, setc, base, len(qs)))
    # subject-wise
    subj_cards = {"P1": [], "P2": []}
    where_s = {}
    for paper in PAPERS:
        for k in PAPER_SUBJECTS[paper]:
            qs = [q for q in hq if q["paper"] == paper and subject_of(q) == k]
            if not qs:
                continue
            qs.sort(key=lambda q: (q["date"], q["set"], q["qno"]))
            qs.sort(key=lambda q: q["date"], reverse=True)
            base = f"hi/ctet/{PAPERS[paper]['slug']}/{SUBJECTS[k][0]}/"
            nm = SUBJ_HI[k]
            h1 = f"CTET {PAPER_HI[paper]} {nm} के पिछले वर्ष के प्रश्न (हिंदी में)"
            title = f"CTET {PAPER_HI[paper]} {nm} PYQ हिंदी में, उत्तर सहित"
            desc = f"CTET {PAPER_HI[paper]} {nm} के {len(qs):,} पिछले वर्ष के प्रश्न हिंदी में, CBSE की आधिकारिक उत्तर कुंजी के साथ। मुफ़्त, बिना लॉगिन।"
            nall = sum(1 for q in live if q["paper"] == paper and subject_of(q) == k)
            intro = f'<p class="lead">{len(qs):,} प्रश्न, केवल {HI_ONLY} के। सभी वर्षों के {nall:,} प्रश्न अंग्रेज़ी पेज पर हैं। <a href="../../../../ctet/{PAPERS[paper]["slug"]}/{SUBJECTS[k][0]}/" lang="en">English version</a></p>'
            crumbs = crumbs0 + [(f"{PAPER_HI[paper]} {nm}", base)]
            OGIMG[base] = f"og-{PAPERS[paper]['slug']}-{SUBJECTS[k][0]}.png"
            w, written = quiz_set(f"hi-{paper}-{k}", base, h1, title, desc, crumbs, qs, intro=intro, lang="hi",
                                  alts=[("hi", base), ("en", base[3:]), ("x-default", base[3:])])
            where_s.update(w); urls += written
            subj_cards[paper].append((k, base, len(qs)))
    # single questions
    for q in hq:
        sid = qslug(q)
        h = HIQ[sid]
        path = f"hi/q/{sid}/"
        up = "../../../"
        ypath, yn = where_y[sid]
        spath, _ = where_s[sid]
        plain = re.sub(r"\s+", " ", h["question"])
        ld = {"@context": "https://schema.org", "@type": "Quiz", "inLanguage": "hi", "name": f"CTET {fdate_hi(q['date'])} {PAPER_HI[q['paper']]} प्र.{q['qno']}",
              **flashcard(SUBJ_HI[subject_of(q)], plain, [h["options"][a - 1] for a in q["answer"]], " या ", EXPL_HI.get(sid))}
        body = f"""<h1 class="qh">CTET {held_hi(q['session'], q['date'])}{',' if 'सत्र' in held_hi(q['session'], q['date']) else ''} {PAPER_HI[q['paper']]} प्रश्न {q['qno']} ({esc(SUBJ_HI[subject_of(q)])})</h1>
<div class="single">{qblock(q, q['qno'], up, show_link=False, lang="hi")}</div>
{next_btn(next_of.get(sid), up + "hi/q/", "अगला प्रश्न")}
<nav class="pager"><a class="pbtn" href="{up}{ypath}#q{yn}">पूरा पेपर</a><a class="pbtn" href="{up}{spath}">{esc(SUBJ_HI[subject_of(q)])} के और प्रश्न</a></nav>
<p class="src">स्रोत: CBSE CTET {held_hi(q['session'], q['date'])}, {PAPER_HI[q['paper']]}{', ' + SHIFT_HI[q['set']] if q['set'] in SHIFT_HI else ''}, प्रश्न {q['qno']}। उत्तर: CBSE की अंतिम उत्तर कुंजी। हिंदी पाठ आधिकारिक पेपर से OCR द्वारा लिया गया है।</p>"""
        crumbs = crumbs0 + [(f"{fdate_hi(q['date'])} {PAPER_HI[q['paper']]}", ypath), (f"प्र.{q['qno']}", path)]
        suffix = f" – CTET {fdate_hi(q['date'])} {PAPER_HI[q['paper']]} प्र.{q['qno']}"
        title = clip(plain, max(20, 60 - len(suffix))) + suffix
        desc = f"{clip(plain, 100)} CTET {fdate_hi(q['date'])} {PAPER_HI[q['paper']]} प्रश्न {q['qno']}, {SUBJ_HI[subject_of(q)]}, CBSE की आधिकारिक उत्तर कुंजी सहित।"
        has_ex = bool(EXPL_HI.get(sid) or EXPL.get(sid))
        write(path + "index.html", page(title, desc, body, path, crumbs, [ld], og_type="article",
                                        image=f"og-{PAPERS[q['paper']]['slug']}-{SUBJECTS[subject_of(q)][0]}.png",
                                        robots_override=None if has_ex else "noindex, follow", lang="hi",
                                        alts=[("hi", path), ("en", f"ctet/q/{sid}/"), ("x-default", f"ctet/q/{sid}/")]))
        if has_ex:
            urls.append(path)
    # Hindi home
    def pcards(paper):
        return "".join(f'<a class="ycard" href="{base[3:]}"><b>{fdate_hi(d)}</b><small>{SHIFT_HI.get(setc, "")} · {n} प्रश्न</small></a>'
                       for d, setc, base, n in cards[paper])
    def scards(paper):
        return "".join(f'<a class="scard" href="{base[3:]}"><i>{SUBJECTS[k][2]}</i><span><b>{SUBJ_HI[k]}</b><small>{n:,} प्रश्न</small></span><em>→</em></a>' for k, base, n in subj_cards[paper])
    faqs = [("क्या ये प्रश्न असली CTET पेपर से हैं?", "हाँ। सभी प्रश्न CBSE के आधिकारिक CTET पेपर से हैं, जो ctet.nic.in पर प्रकाशित हैं। उत्तर CBSE की अंतिम उत्तर कुंजी से हैं।"),
            ("हिंदी में कौन-से पेपर उपलब्ध हैं?", f"अभी दिसंबर 2022 के कंप्यूटर आधारित (CBT) पेपर, जिनमें CBSE ने हर प्रश्न हिंदी में भी दिया था। कुल {len(hq):,} प्रश्न। बाकी वर्षों के हिंदी प्रश्न जोड़े जा रहे हैं।"),
            ("क्या PYQ Karo मुफ़्त है?", "हाँ, पूरी तरह मुफ़्त है और लॉगिन की ज़रूरत नहीं। आपका स्कोर और बुकमार्क आपके ब्राउज़र में ही सेव रहते हैं।"),
            ("CTET में कितने प्रश्न आते हैं?", "हर पेपर में 150 बहुविकल्पीय प्रश्न होते हैं, हर प्रश्न 1 अंक का, समय 2 घंटे 30 मिनट। कोई नेगेटिव मार्किंग नहीं है।")]
    body = f"""{home_top('../', 'hi', byid, 'CTET पिछले वर्ष के प्रश्न पत्र हिंदी में', tries)}
<p class="lead intro">{len(hq):,} प्रश्न हिंदी में, CBSE की आधिकारिक उत्तर कुंजी के साथ। मुफ़्त, बिना लॉगिन। अभी हिंदी में केवल {HI_ONLY} के प्रश्न हैं; सभी वर्षों के {len(live):,} प्रश्न अंग्रेज़ी में हैं। <a href="../" lang="en" data-l="0">English में देखें</a></p>
<h2 id="paper-1">पेपर 1 के विषय, हिंदी में (कक्षा 1–5)</h2><div class="sgrid">{scards("P1")}</div>
<h2 id="paper-2">पेपर 2 के विषय, हिंदी में (कक्षा 6–8)</h2><div class="sgrid">{scards("P2")}</div>
<h2 id="papers">वर्षवार प्रश्न पत्र, हिंदी में</h2>
<h3>पेपर 1</h3><div class="ygrid">{pcards("P1")}</div>
<h3>पेपर 2</h3><div class="ygrid">{pcards("P2")}</div>
<section class="seo"><h2>अक्सर पूछे जाने वाले प्रश्न</h2>{faq_html(faqs)}</section>"""
    write("hi/index.html", page(f"CTET पिछले वर्ष के प्रश्न हिंदी में ({HI_ONLY}) | PYQ Karo",
                                f"{len(hq):,} CTET पिछले वर्ष के प्रश्न हिंदी में, CBSE की आधिकारिक उत्तर कुंजी के साथ। पेपर 1 और पेपर 2, विषयवार और वर्षवार। मुफ़्त, बिना लॉगिन।",
                                body, "hi/", None, [faq_ld(faqs)], lang="hi", alts=[("hi", "hi/"), ("en", ""), ("x-default", "")],
                                head=HOME_HEAD, foot=app_script("../")))
    urls.append("hi/")
    return urls


def main():
    if os.path.isdir(OUT):
        shutil.rmtree(OUT)
    shutil.copytree(os.path.join(ROOT, "site_src", "assets"), os.path.join(OUT, "assets"))
    # files that must stay at the site root (e.g. Google Search Console verification)
    rootdir = os.path.join(ROOT, "site_src", "root")
    if os.path.isdir(rootdir):
        for f in os.listdir(rootdir):
            shutil.copy2(os.path.join(rootdir, f), os.path.join(OUT, f))
    data = []
    for f in sorted(os.listdir(os.path.join(ROOT, "data"))):
        if f.endswith(".json"):
            data += json.load(open(os.path.join(ROOT, "data", f), encoding="utf-8"))
    live = [q for q in data if q["status"] != "flagged" and q["answer"]]
    vocab = {}
    for q in live:
        for w in re.findall(r"[a-z]{3,}", " ".join([q["question"], q["context"] or ""] + q["options"]).lower().replace("-\n", "§").replace("- ", "§")):
            vocab[w] = vocab.get(w, 0) + 1
    vocab = {w for w, c in vocab.items() if c >= 2}
    for q in live:
        q["question"] = fix_text(q["question"], vocab)
        q["context"] = fix_text(q["context"], vocab)
        q["options"] = [fix_text(o, vocab) for o in q["options"]]
    # explanations: data/explanations/*.json  {question-slug: text}
    # Hindi ones: data/explanations-hi/*.json, same keys
    for store, folder in ((EXPL, "explanations"), (EXPL_HI, "explanations-hi")):
        store.clear()
        edir = os.path.join(ROOT, "data", folder)
        if os.path.isdir(edir):
            for f in sorted(os.listdir(edir)):
                if f.endswith(".json"):
                    store.update(json.load(open(os.path.join(edir, f), encoding="utf-8")))
    DOUBTS.clear()
    dpath = os.path.join(ROOT, "data", "review", "key-doubts.json")
    if os.path.exists(dpath):
        DOUBTS.update(json.load(open(dpath, encoding="utf-8")).keys())
    # Hindi text: data/hindi/*.json  {question record id: {question, options}}
    HIQ.clear()
    hdir = os.path.join(ROOT, "data", "hindi")
    rid2slug = {q["id"]: qslug(q) for q in live}
    if os.path.isdir(hdir):
        for f in sorted(os.listdir(hdir)):
            if f.endswith(".json"):
                for rid, h in json.load(open(os.path.join(hdir, f), encoding="utf-8")).items():
                    if rid in rid2slug and len(h["options"]) == 4:
                        HIQ[rid2slug[rid]] = {"question": appdata.punct(h["question"]), "options": [appdata.punct(o) for o in h["options"]]}
    partorder = {"I": 1, "II": 2, "III": 3, "IV": 4, "V": 5}
    urls = []
    weights = weightage.compute(data, subject_of)
    codes = json.load(open(os.path.join(ROOT, "data", "topics", "topics.json"), encoding="utf-8"))
    topic_of = {qslug(q): codes[q["id"]] for q in live if q["id"] in codes}
    topic_names = {(p, k): weightage.topics_of(p, k) for p in PAPERS for k in PAPER_SUBJECTS[p]}
    TOPIC_PAGES.clear()
    for (p, k), names in topic_names.items():
        for t in names:
            if sum(1 for q in live if q["paper"] == p and subject_of(q) == k and topic_of.get(qslug(q)) == t) >= 5:
                TOPIC_PAGES.add((p, k, t))

    hi_pslugs = {f"{q['date']}-{PAPERS[q['paper']]['slug']}" for q in live if qslug(q) in HIQ}
    hi_subj = {(q["paper"], subject_of(q)) for q in live if qslug(q) in HIQ}
    # ---- year-wise: one quiz per exam paper
    groups = {}
    for q in live:
        groups.setdefault((q["session"], q["date"], q["paper"], q["set"]), []).append(q)
    year_where = {}
    next_of = {}  # question -> the one after it in the same paper
    papers = []  # (paper, session, date, set, pslug, n, subjects)
    for (session, d, paper, setc), qs in sorted(groups.items(), key=lambda kv: (kv[0][1], kv[0][2]), reverse=True):
        qs.sort(key=lambda q: (partorder[q["part"]], q["qno"]))
        pslug = f"{d}-{PAPERS[paper]['slug']}"
        pname = PAPERS[paper]["short"]
        shift = f", {setc} shift" if setc in ("Morning", "Evening") else ""
        h1 = f"CTET {session} {pname} Question Paper ({'' if fdate(d, '%b %Y') == session else 'held '}{fdate(d, '%d %B %Y')}{shift})"
        title = (f"CTET {fdate(d)} {pname} Question Paper with Answer Key ({setc})" if shift
                 else f"CTET {session} {pname} Question Paper with Answer Key ({fdate(d, '%d %b')})")
        desc = (f"Solve all {len(qs)} questions of the CTET {session} {PAPERS[paper]['name']} paper held on {fdate(d, '%d %B %Y')}{shift}, "
                f"with the official CBSE answer key. Free, no login.")
        subj = [k for k in PAPER_SUBJECTS[paper] if any(subject_of(q) == k for q in qs)]
        # section jump links (filled after we know page numbers)
        first_of = {}
        for i, q in enumerate(qs):
            first_of.setdefault(subject_of(q), i + 1)
        jumps = " ".join(
            f'<a href="{"" if (n - 1) // PER_PAGE == 0 else f"page-{(n - 1) // PER_PAGE + 1}/"}#q{n}">{esc(SUBJECTS[k][1])}</a>'
            for k, n in first_of.items())
        note = (" Paper 2 has two streams: Mathematics & Science, and Social Studies. Jump to yours below." if paper == "P2" else "")
        full = sum(60 if k == "sst" else 30 for k in PAPER_SUBJECTS[paper])
        gone = [SUBJECTS[k][1] for k in PAPER_SUBJECTS[paper] if k not in subj]
        here = (f"{len(qs)} of this paper's {full} questions{' (both streams)' if paper == 'P2' else ''} are here, with the numbers they have in the booklet."
                + (f" The {' and '.join(gone)} section is not on the site." if gone else "")
                + " The rest are left out because they need a figure, their text did not come out clearly, or CBSE dropped them.")
        intro = f'<p class="lead">{esc(setlabel(setc))}, English version.{note} Tap an option to check your answer.</p><p class="muted">{here}</p><p class="jumps">Sections: {jumps}</p>'
        crumbs = [("Home", ""), ("CTET", "ctet/"), (f"{pname} year wise", f"ctet/{PAPERS[paper]['slug']}/year-wise/"), (f"{session} ({fdate(d)})", f"ctet/{pslug}/")]
        alts = [("en", f"ctet/{pslug}/"), ("hi", f"hi/ctet/{pslug}/"), ("x-default", f"ctet/{pslug}/")] if pslug in hi_pslugs else None
        intro = intro.replace("</p><p class=\"muted\">", f' <a href="pdf/">Question paper PDF with answer key</a>.</p><p class="muted">', 1)
        where, written = quiz_set(pslug, f"ctet/{pslug}/", h1, title, desc, crumbs, qs, intro=intro, alts=alts, real_no=True, title_max=70)
        written.append(pdf_page(qs, pslug, session, d, paper, setc, crumbs))
        # the section links on page 1 are relative to page 1; make them work from page 1 only
        year_where.update(where)
        for a, b in zip(qs, qs[1:]):
            next_of[qslug(a)] = b
        urls += written
        papers.append((paper, session, d, setc, pslug, len(qs), subj))

    # ---- subject-wise quizzes
    subj_counts = {}
    subj_where = {}
    subj_order = {}
    for paper in PAPERS:
        for k in PAPER_SUBJECTS[paper]:
            qs = [q for q in live if q["paper"] == paper and subject_of(q) == k]
            qs.sort(key=lambda q: (q["date"], q["set"], q["qno"]), reverse=False)
            qs.sort(key=lambda q: q["date"], reverse=True)  # newest exam first, question order kept within an exam
            if not qs:
                continue
            subj_counts[(paper, k)] = len(qs)
            slug, name, _ = SUBJECTS[k]
            pname = PAPERS[paper]["short"]
            years = sorted({q["date"][:4] for q in qs})
            h1 = f"CTET {pname} {name} Previous Year Questions"
            title = f"CTET {pname} {name} PYQs with Answers ({years[0]}–{years[-1]})"
            desc = (f"Practise {len(qs):,} CTET {pname} {name} previous year questions from {years[0]} to {years[-1]}, "
                    f"with CBSE's official answer key. Topic coverage, preparation tips and FAQs. Free, no login.")
            what, topics, tip = SUBJECT_TEXT[k]
            exams = len({(q["date"], q["set"]) for q in qs})
            intro = f'<p class="lead">{len(qs):,} questions from {exams} CTET papers, newest first. Tap an option to check it instantly.</p>'
            faqs = [
                (f"How many {name} questions come in CTET {pname}?", what),
                (f"How many {name} previous year questions are on PYQ Karo?",
                 f"{len(qs):,} questions from {exams} CTET {pname} exams held between {years[0]} and {years[-1]}, each with CBSE's official answer."),
                (f"How should I prepare {name} for CTET?", tip),
            ]
            tail = f"""<section class="seo"><h2>About CTET {esc(pname)} {esc(name)}</h2><p>{esc(what)}</p>
<h3>Topics covered</h3><ul>{''.join(f'<li>{esc(t)}</li>' for t in topics)}</ul>
<h3>Topic-wise weightage</h3>{weight_table(weights[(paper, k)], f"Average marks per paper, out of {weights[(paper, k)]['total']}, counted from {weights[(paper, k)]['papers']} papers", lambda t, n: topic_link("../", paper, k, t, n))}
<p><a href="../weightage/">Full CTET {esc(pname)} weightage →</a></p>
<h3>How to prepare</h3><p>{esc(tip)}</p>
<h3>Frequently asked questions</h3>{faq_html(faqs)}
<h3>More {esc(pname)} practice</h3><p class="links">{' · '.join(f'<a href="../{SUBJECTS[o][0]}/">{esc(SUBJECTS[o][1])}</a>' for o in PAPER_SUBJECTS[paper] if o != k)} · <a href="../year-wise/">Year-wise papers</a></p></section>"""
            crumbs = [("Home", ""), ("CTET", "ctet/"), (f"{pname} subject wise", f"ctet/{PAPERS[paper]['slug']}/subject-wise/"), (name, f"ctet/{PAPERS[paper]['slug']}/{slug}/")]
            OGIMG[f"ctet/{PAPERS[paper]['slug']}/{slug}/"] = f"og-{PAPERS[paper]['slug']}-{slug}.png"
            sb = f"ctet/{PAPERS[paper]['slug']}/{slug}/"
            alts = [("en", sb), ("hi", "hi/" + sb), ("x-default", sb)] if (paper, k) in hi_subj else None
            subj_order[(paper, k)] = [qslug(q) for q in qs]
            where, written = quiz_set(f"{paper}-{k}", sb, h1, title, desc, crumbs, qs,
                                      intro=intro, tail=tail, extra_ld=[faq_ld(faqs)], alts=alts)
            subj_where.update(where)
            urls += written

    # ---- one list page for every topic of the weightage table
    for (paper, k), names in topic_names.items():
        pname, sname, sslug = PAPERS[paper]["short"], SUBJECTS[k][1], f"ctet/{PAPERS[paper]['slug']}/{SUBJECTS[k][0]}/"
        marks = {t: (m, r) for t, _, m, r in weights[(paper, k)]["rows"]}
        for t, name in names.items():
            if (paper, k, t) not in TOPIC_PAGES:
                continue
            qs = sorted((q for q in live if q["paper"] == paper and subject_of(q) == k and topic_of.get(qslug(q)) == t),
                        key=lambda q: (q["date"], q["qno"]))
            qs.sort(key=lambda q: q["date"], reverse=True)
            years = sorted({q["date"][:4] for q in qs})
            base = f"{sslug}{topic_slug(name)}/"
            short = {"cdp": "CDP", "evs": "EVS", "sst": "SST"}.get(k, sname)
            plain_name = re.sub(r"\s*\((?!Gardner).*?\)", "", name)
            h1 = f"{plain_name}: CTET {pname} {short} Questions"
            title = f"{plain_name}: CTET {pname} {short} PYQs with Answers"
            m, r = marks.get(t, (0, 0))
            desc = (f"{len(qs)} CTET {pname} {sname} previous year questions on {plain_name} ({years[0]} to {years[-1]}), "
                    f"with CBSE's official answers and short explanations. Free, no login.")
            intro = (f'<p class="lead">{len(qs)} questions on this topic from CTET {pname} {esc(sname)}, newest first. '
                     + (f"It carries about {m:.1f} marks in an average paper. " if m else "") + "Tap an option to check it instantly.</p>")
            others = " · ".join(topic_link("../../", paper, k, o, n) for o, n in names.items() if o != t and (paper, k, o) in TOPIC_PAGES)
            tail = (f'<section class="seo"><h2>Other {esc(sname)} topics in {esc(pname)}</h2><p class="links">{others}</p>'
                    f'<p class="links"><a href="../">All {esc(sname)} questions</a> · <a href="../../weightage/">{esc(pname)} weightage of every topic</a></p></section>')
            crumbs = [("Home", ""), ("CTET", "ctet/"), (f"{pname} subject wise", f"ctet/{PAPERS[paper]['slug']}/subject-wise/"), (sname, sslug), (plain_name, base)]
            OGIMG[base] = f"og-{PAPERS[paper]['slug']}-{SUBJECTS[k][0]}.png"
            _, written = quiz_set(f"{paper}-{k}-topic-{t}", base, h1, title, desc, crumbs, qs, intro=intro, tail=tail, title_max=70)
            urls += written

    # ---- single-question pages
    thin = set()
    byid = {qslug(q): q for q in live}
    for sid, q in byid.items():
        path = f"ctet/q/{sid}/"
        up = "../../../"
        ypath, yn = year_where[sid]
        session, paper = q["session"], q["paper"]
        pname = PAPERS[paper]["short"]
        plain = re.sub(r"\s+", " ", q["question"])
        ld = {"@context": "https://schema.org", "@type": "Quiz", "name": f"CTET {fdate(q['date'])} {pname} Q{q['qno']}", "dateModified": "__LASTMOD__",
              **flashcard(SUBJECTS[subject_of(q)][1], plain, [q["options"][a - 1] for a in q["answer"]], " or ", EXPL.get(sid))}
        spath, _ = subj_where[sid]
        shiftw = f" {q['set']}" if q["set"] in ("Morning", "Evening") else ""
        body = f"""<h1 class="qh">CTET {held(session, q['date'])}{shiftw}{',' if 'held' in held(session, q['date']) else ''} {esc(pname)} Question {q['qno']}: {esc(SUBJECTS[subject_of(q)][1])}</h1>
{passage(q['context'], 1) if q['context'] else ''}
<div class="single">{qblock(q, q['qno'], up, show_link=False)}</div>
{next_btn(next_of.get(sid), up + "ctet/q/", "Next question")}
<nav class="pager"><a class="pbtn" href="{up}{ypath}#q{yn}">Full paper</a><a class="pbtn" href="{up}{spath}">More {esc(SUBJECTS[subject_of(q)][1])} PYQs</a></nav>
<p class="src">Source: CBSE CTET {esc(held(session, q['date']))}, {esc(PAPERS[paper]['name'])}, {esc(setlabel(q['set']))}, Q{q['qno']}. Answer: CBSE final answer key{' · explanation written by PYQ Karo' if EXPL.get(sid) else ''} · <a href="{up}about/">how we check answers</a>.</p>"""
        if sid in HIQ:
            body += f'<p class="src"><a href="{up}hi/q/{sid}/" lang="hi" hreflang="hi">यह प्रश्न हिंदी में देखें →</a></p>'
        order = subj_order[(paper, subject_of(q))]
        i0 = order.index(sid)
        rest = order[i0 + 1:] + order[:i0]
        tp = topic_of.get(sid)
        same = [x for x in rest if topic_of.get(x) == tp and EXPL.get(x)] if tp and tp != "comp" else []
        rel = (same + [x for x in rest if EXPL.get(x) and x not in same[:3]])[:3]
        if rel:
            tn = weightage.topics_of(paper, subject_of(q)).get(tp, "")
            more = (paper, subject_of(q), tp) in TOPIC_PAGES and same
            head2 = f"More questions on {esc(tn)}" if more else "Related questions"
            body += f'<section class="related"><h2>{head2}</h2>'
            if more:
                pdir = f"{up}ctet/{PAPERS[paper]['slug']}/"
                body += "<p>" + topic_link(pdir, paper, subject_of(q), tp, tn, f"All {len(same) + 1} questions on this topic") + "</p>"
            body += '<ul>' + "".join(
                f'<li><a href="{up}ctet/q/{x}/">{esc(clip(re.sub(chr(92) + "s+", " ", byid[x]["question"]), 90))}</a></li>' for x in rel) + "</ul></section>"
        crumbs = [("Home", ""), ("CTET", "ctet/"), (f"{session} {pname}", ypath), (f"Q{q['qno']}", path)]
        mon = fdate(q["date"])
        suffix = f" – CTET {mon} Paper {paper[1]}{' SST' if subject_of(q) == 'sst' else ''} Q{q['qno']}"
        kw = title_phrase(q["question"]) or SUBJECTS[subject_of(q)][1]
        if len(kw) < 24 or re.match(r"(?:Which|What) of these statements? (?:is|are|is/are)\b.{0,16}$", kw):    # says too little by itself
            kw += f" ({TITLE_SUBJ[subject_of(q)]})"
        qtitle = kw + suffix + (" Answer" if len(kw + suffix) <= 63 else "")
        qdesc = f"{clip(plain, 105)} CTET {fdate(q['date'])} Paper {paper[1]} Q{q['qno']}, {SUBJECTS[subject_of(q)][1]}, with CBSE's official answer."
        has_ex = bool(EXPL.get(sid))
        if not has_ex:
            thin.add(path)
        write(path + "index.html", page(qtitle, title_max=130, desc=qdesc, body=body, path=path, crumbs=crumbs, extra_ld=[ld], og_type="article", image=f"og-{PAPERS[paper]['slug']}-{SUBJECTS[subject_of(q)][0]}.png",
                                        robots_override=None if has_ex else "noindex, follow",
                                        alts=[("en", path), ("hi", f"hi/q/{sid}/"), ("x-default", path)] if sid in HIQ else None))
        urls.append(path)

    # ---- hubs
    def subject_cards(paper, up):
        s = PAPERS[paper]["slug"]
        return "".join(
            f'<a class="scard" data-name="{esc(SUBJECTS[k][1].lower())} {PAPERS[paper]["short"].lower()}" href="{up}ctet/{s}/{SUBJECTS[k][0]}/">'
            f'<i>{SUBJECTS[k][2]}</i><span><b>{esc(SUBJECTS[k][1])}{vh(", " + PAPERS[paper]["short"])}</b><small>{subj_counts[(paper, k)]:,} PYQs</small></span><em>→</em></a>'
            for k in PAPER_SUBJECTS[paper] if (paper, k) in subj_counts)

    def year_cards(paper, up):
        out, cur = [], None
        for p, session, d, setc, pslug, n, subj in papers:
            if p != paper:
                continue
            if session != cur:
                if cur is not None:
                    out.append("</div>")
                cur = session
                cnt = sum(1 for x in papers if x[0] == paper and x[1] == session)
                extra = (f" · computer-based, {cnt} shifts" if setc in ("Morning", "Evening") else f" · {cnt} exam dates") if cnt > 1 else ""
                out.append(f'<h2 class="yh">CTET {esc(session)}<small>{extra}</small></h2><div class="ygrid">')
            shift = f" · {setc}" if setc in ("Morning", "Evening") else ""
            out.append(f'<a class="ycard" data-name="{esc(session.lower())} {d} {fdate(d).lower()}" href="{up}ctet/{pslug}/"><b>{'' if fdate(d, '%b %Y') == session else 'Held '}{fdate(d)}{shift}</b><small>{n} questions</small></a>')
        out.append("</div>")
        return "".join(out)

    total = len(live)
    verified = sum(q["status"] == "verified" for q in live)
    for paper in PAPERS:
        s, pname = PAPERS[paper]["slug"], PAPERS[paper]["short"]
        n = sum(1 for q in live if q["paper"] == paper)
        npap = sum(1 for x in papers if x[0] == paper)
        path = f"ctet/{s}/subject-wise/"
        body = f"""<h1>CTET {pname} Subject Wise Questions</h1>
<p class="lead">All {n:,} {pname} previous year questions, grouped by subject. Pick a subject and practise questions from every exam since 2018.</p>
{search_box('Search a subject or any question…', True)}{RESUME}<div class="sgrid">{subject_cards(paper, '../../../')}</div>
<h2>Topic wise</h2><p class="muted">Every topic of CTET {pname}, with its previous year questions.</p>
{''.join(f'<h3>{esc(SUBJECTS[k][1])}</h3><p class="links">' + " · ".join(topic_link("../", paper, k, t, n) for t, n in topic_names[(paper, k)].items() if (paper, k, t) in TOPIC_PAGES) + "</p>" for k in PAPER_SUBJECTS[paper])}"""
        write(path + "index.html", page(f"CTET {pname} Subject Wise PYQs with Answers | {SITE}",
                                        f"CTET {PAPERS[paper]['name']} previous year questions subject wise: " + ", ".join(SUBJECTS[k][1] for k in PAPER_SUBJECTS[paper]) + ". Official answers, free.",
                                        body, path, [("Home", ""), ("CTET", "ctet/"), (f"{pname} subject wise", path)], image=f"og-{s}.png"))
        urls.append(path)
        path = f"ctet/{s}/year-wise/"
        body = f"""<h1>CTET {pname} Year Wise Question Papers</h1>
<p class="lead">{npap} original CTET {pname} papers, newest first. Attempt any one as it was set in the exam.</p>
{search_box('Search by year or date, e.g. 2024 or Jan 2023…', True)}{RESUME}{year_cards(paper, '../../../')}"""
        write(path + "index.html", page(f"CTET {pname} Previous Year Question Papers (2018–2026) with Answer Key",
                                        f"All {npap} CTET {PAPERS[paper]['name']} previous year question papers from 2018 to 2026, with CBSE's official answer key. Free online practice.",
                                        body, path, [("Home", ""), ("CTET", "ctet/"), (f"{pname} year wise", path)], image=f"og-{s}.png"))
        urls.append(path)

    for paper in PAPERS:
        urls.append(weightage_page(paper, weights, sum(1 for x in papers if x[0] == paper)))

    def paper_card(paper, up):
        s, pname = PAPERS[paper]["slug"], PAPERS[paper]["short"]
        n = sum(1 for q in live if q["paper"] == paper)
        npap = sum(1 for x in papers if x[0] == paper)
        return (f'<div class="pcard"><span class="tag">CTET {pname}</span><h2>{esc(PAPERS[paper]["name"])}</h2>'
                f'<p class="muted">For {PAPERS[paper]["who"]} · {n:,} PYQs · {npap} papers</p>'
                f'<p><a href="{up}ctet/{s}/subject-wise/">Subject wise →</a><a href="{up}ctet/{s}/year-wise/">Year wise →</a><a href="{up}ctet/{s}/weightage/">Weightage →</a></p></div>')

    hub = f"""<h1>CTET Previous Year Questions</h1>
<p class="lead">{total:,} solved questions from {len(papers)} CTET papers (2018–2026). Practise by subject or attempt a full paper.</p>
{RESUME}<div class="pgrid2">{paper_card('P1', '../')}{paper_card('P2', '../')}</div>
<h2>Topic-wise weightage</h2>{weight_cards('../')}
<h2>Paper 1 subjects</h2><div class="sgrid">{subject_cards('P1', '../')}</div>
<h2>Paper 2 subjects</h2><div class="sgrid">{subject_cards('P2', '../')}</div>"""
    write("ctet/index.html", page(f"CTET Previous Year Question Papers with Answers (2018–2026) | {SITE}",
                                  f"{total:,} CTET previous year questions for Paper 1 and Paper 2, subject wise and year wise, with CBSE's official answer key.",
                                  hub, "ctet/", [("Home", ""), ("CTET", "ctet/")]))
    urls.append("ctet/")

    latest = {p: next(x for x in papers if x[0] == p) for p in PAPERS}
    tries = appdata.write_try(live, write, subject_of, qslug, EXPL, EXPL_HI, HIQ, DOUBTS)
    home = f"""{home_top('', 'en', byid, 'CTET previous year questions with answers', tries)}
<p class="lead intro">{total:,} solved questions from {len(papers)} official papers, 2018 to 2026, with CBSE's own answer key. Free, no login.</p>
{search_box('Search any question, subject or year, e.g. Piaget, fractions, 2024…')}
<div class="dup"><h2>Paper 1 subjects (Classes I–V)</h2><div class="sgrid">{subject_cards('P1', '')}</div>
<h2>Paper 2 subjects (Classes VI–VIII)</h2><div class="sgrid">{subject_cards('P2', '')}</div>
<h2>Topic-wise weightage</h2>{weight_cards('')}
<h2>Year wise papers</h2><div class="ygrid">
<a class="ycard" href="ctet/paper-1/year-wise/"><b>All Paper 1 papers</b><small>{sum(1 for x in papers if x[0] == 'P1')} papers</small></a>
<a class="ycard" href="ctet/paper-2/year-wise/"><b>All Paper 2 papers</b><small>{sum(1 for x in papers if x[0] == 'P2')} papers</small></a>
<a class="ycard" href="ctet/{latest['P1'][4]}/"><b>Latest: {esc(latest['P1'][1])} Paper 1</b><small>{latest['P1'][5]} questions</small></a>
<a class="ycard" href="ctet/{latest['P2'][4]}/"><b>Latest: {esc(latest['P2'][1])} Paper 2</b><small>{latest['P2'][5]} questions</small></a></div></div>
<h2>Why practise on PYQ Karo</h2><div class="whyp">
<div><b>Official answers</b><p>Every answer is taken from CBSE's final answer key, after objections were settled.</p></div>
<div><b>Instant check</b><p>Tap an option and see right away if you got it. Your score is kept as you go.</p></div>
<div><b>Pick up where you left off</b><p>Your progress and bookmarks stay saved in your browser, with no account needed.</p></div>
<div><b>{len(papers)} papers since 2018</b><p>Including 41 computer-based shift papers of the December 2022 exam.</p></div></div>
<section class="seo"><h2>About CTET</h2><p>The Central Teacher Eligibility Test (CTET) is conducted by CBSE, usually twice a year. Paper 1 is for teachers of Classes I–V and Paper 2 for Classes VI–VIII. Each paper has 150 one-mark multiple-choice questions, to be finished in 2½ hours, with no negative marking. Solving previous year questions is the fastest way to learn the pattern, because CBSE tests the same ideas again and again.</p>
<h2>Frequently asked questions</h2>{faq_html(HOME_FAQ)}</section>"""
    site_ld = {"@context": "https://schema.org", "@type": "WebSite", "name": SITE, "alternateName": ["PYQKaro"], "url": BASE_URL,
               "description": "Free CTET previous year questions with official answers."}
    org_ld = {"@context": "https://schema.org", "@type": "Organization", "name": SITE, "url": BASE_URL, "logo": BASE_URL + "assets/icon-512.png"}
    write("index.html", page(f"CTET PYQs 2026 – {total:,} Previous Year Questions with Answers | {SITE}",
                             f"Free CTET previous year questions for Paper 1 & Paper 2, subject wise and year wise (2018–2026), with CBSE's official answer key. Instant check, no login.",
                             home, "index.html", None, [site_ld, org_ld, faq_ld(HOME_FAQ)],
                             alts=[("en", ""), ("hi", "hi/"), ("x-default", "")] if HIQ else None, head=HOME_HEAD, foot=app_script(""), title_max=72))
    urls.insert(0, "")
    practice_page()
    appdata.build(live, ROOT, write, weights, PAPER_SUBJECTS, subject_of, qslug, EXPL, EXPL_HI, HIQ, DOUBTS)

    nex = sum(1 for q in live if EXPL.get(qslug(q)))
    about = f"""<h1>About PYQ Karo and how we check answers</h1>
<p class="lead">PYQ Karo is a free practice site for CTET candidates. Every question on it is a real question from an official CBSE CTET paper, and every answer comes from CBSE's own final answer key. There is no login and no paywall.</p>
<h2>Why we built it</h2>
<p>Previous year questions are the best guide to CTET because CBSE tests the same ideas again and again. But the official papers are scattered across dozens of PDFs and Google Drive links, many in two columns of English and Hindi, and the answer keys are separate documents. Most PYQ sites either hide the questions behind a sign-up or retype them with mistakes. We wanted one clean place where a teacher-aspirant can open any CTET paper since 2018, tap an answer and see at once whether it is right.</p>
<h2>Where the questions come from</h2>
<ol class="steps"><li><b>Official papers only.</b> We download the question booklets that CBSE publishes on ctet.nic.in: {len(papers)} papers from December 2018 to March 2026 so far. The December 2022 exam was computer-based, so its 41 shift papers here exist only as images. We read those with OCR and then checked every word against a dictionary of words that appear in printed CTET papers.</li>
<li><b>Matched to the right key.</b> Each booklet has a set code (or, for computer-based tests, a question ID). We match each question to that exact set in CBSE's final answer key, so the answer you see is the one CBSE used to mark that paper.</li>
<li><b>Final key, not provisional.</b> CBSE first publishes a provisional key, takes objections from candidates, and then publishes a final key. We use only the final key. Where CBSE accepted more than one option, we show every accepted option. Where CBSE dropped a question, we leave it out.</li></ol>
<h2>How we check the text</h2>
<p>Turning a PDF into clean text is where most errors creep in. Every question goes through automatic checks before it is published:</p>
<ul><li>four options, none empty and no two the same;</li><li>no text from the Hindi column mixed into the English;</li><li>no text that spilled over from the next question;</li><li>no broken maths symbols (×, ÷, °, ², ₹) and no OCR misreads;</li><li>no question that depends on a figure or table we could not reproduce.</li></ul>
<p>A question that fails any check is held back. About 2,000 questions are held back today, mostly ones with figures, tables or maths layouts. They will be added once they have been fixed by hand.</p>
<h2>Independent solve</h2>
<p>Official keys are occasionally wrong, so we solved every question afresh without looking at the key. This was done by software in January 2027 and covered all {total:,} questions. It agreed with CBSE's key on about 96 in 100. Where it did not, we looked at the question again. We always show CBSE's answer, because that is the answer the exam used, and {len(DOUBTS)} questions carry an “under review” note because another option looks as good or better. A <span class="chip ok">✓ Verified</span> badge marks {verified:,} questions that were also matched one by one in an earlier check.</p>
<h2>Explanations</h2>
<p>Every question has a short explanation: why the correct option is right and, where it helps, why the others are not. Explanations are written to agree with CBSE's final key and with the NCERT and NCF ideas that CTET tests. Where the official key itself looks doubtful, the question carries an “under review” note and says why. {nex:,} questions have an explanation today.</p>
<h2>What we don't do</h2>
<p>We don't change questions to make them easier, we don't invent questions and call them PYQs, and we don't guess answers. If something is uncertain, we say so or leave it out. PYQ Karo is an independent site and is not affiliated with CBSE or the Government of India.</p>
<h2>Corrections</h2>
<p>If you find a typing mistake, a wrong answer or an explanation you disagree with, please <a href="../contact/">report it</a> with the question link. Every report is checked against the original paper and CBSE's key, and corrections go live in the next update, usually within a few days.</p>
<h2>Current status</h2>
<p>{total:,} questions live from {len(papers)} papers · all solved again in January 2027 · {nex:,} with explanations · last updated {date.today().strftime('%d %B %Y')}.</p>"""
    write("about/index.html", page(f"About {SITE}: how we check CTET answers", "How PYQ Karo sources every CTET question from official CBSE papers, matches it to CBSE's final answer key, checks the text and adds explanations.",
                                   about, "about/", [("Home", ""), ("How we check", "about/")]))
    urls.append("about/")
    urls += info_pages(len(live))
    urls += build_hindi(live, partorder, byid, tries)
    # search index: pages first, then every live question
    idx = [["p", "Home", "PYQ Karo home CTET previous year questions", ""]]
    for paper in PAPERS:
        s_ = PAPERS[paper]["slug"]; pn = PAPERS[paper]["short"]
        idx.append(["p", f"CTET {pn} subject wise", f"ctet {pn} subject wise {PAPERS[paper]['name']}", f"ctet/{s_}/subject-wise/"])
        idx.append(["p", f"CTET {pn} year wise papers", f"ctet {pn} year wise previous year papers question paper", f"ctet/{s_}/year-wise/"])
        idx.append(["p", f"CTET {pn} topic-wise weightage", f"ctet {pn} topic wise subject wise weightage marks distribution important topics", f"ctet/{s_}/weightage/"])
        for k in PAPER_SUBJECTS[paper]:
            if (paper, k) in subj_counts:
                nm = SUBJECTS[k][1]
                alias = {"cdp": "cdp pedagogy child development psychology", "evs": "evs environment", "sst": "sst social science history geography civics",
                         "eng1": "english language 1 l1", "eng2": "english language 2 l2", "maths": "maths math", "science": "science"}[k]
                idx.append(["p", f"CTET {pn} {nm} PYQs", f"ctet {pn} {nm} {alias}", f"ctet/{s_}/{SUBJECTS[k][0]}/"])
    for p, session, d, setc, pslug, n, subj in papers:
        shift = f" {setc}" if setc in ("Morning", "Evening") else ""
        idx.append(["p", f"CTET {session} {PAPERS[p]['short']} ({fdate(d)}{shift})",
                    f"ctet {session} {PAPERS[p]['short']} {fdate(d)} {fdate(d, '%d %B %Y')} {d}{shift} question paper", f"ctet/{pslug}/"])
    for (p, k), names in topic_names.items():
        for t, n in names.items():
            if (p, k, t) in TOPIC_PAGES:
                idx.append(["p", f"{n}: CTET {PAPERS[p]['short']} {SUBJECTS[k][1]}", f"{n} topic ctet {PAPERS[p]['short']} {SUBJECTS[k][1]}", f"ctet/{PAPERS[p]['slug']}/{SUBJECTS[k][0]}/{topic_slug(n)}/"])
    for sid, q in sorted(byid.items(), key=lambda x: x[1]["date"], reverse=True):    # newest first, so they come first among equal matches
        qt = re.sub(r"\s+", " ", q["question"])[:240]
        ot = " | ".join(o[:60] for o in q["options"])
        idx.append(["q", f"{exam_label(q)} · {PAPERS[q['paper']]['short']} Q{q['qno']} · {SUBJECTS[subject_of(q)][1]}", qt + " || " + ot, f"ctet/q/{sid}/"]
                   + ([re.sub(r"\s+", " ", HIQ[sid]["question"])[:240]] if sid in HIQ else []))
    write("assets/search.json", json.dumps(idx, ensure_ascii=False, separators=(",", ":")))
    write("search/index.html", page(f"Search CTET questions | {SITE}", "Search all CTET previous year questions, subjects and papers on PYQ Karo.",
                                    '<h1>Search CTET questions</h1>' + search_box("Type a word from any question, a subject or a year…") +
                                    '<div id="sfull"><p class="muted">Search across all ' + f"{total:,}" + ' questions, every subject and every paper.</p></div>',
                                    "search/", [("Home", ""), ("Search", "search/")], robots_override="noindex, follow"))
    write("bookmarks/index.html", page(f"My bookmarks | {SITE}", "Questions you starred on PYQ Karo.",
                                       '<h1>★ My bookmarks</h1><p class="lead">Questions you starred are saved in this browser.</p><div id="bmlist"><p class="muted">No bookmarks yet. Tap ☆ on any question to save it here.</p></div>',
                                       "bookmarks/", [("Home", ""), ("Bookmarks", "bookmarks/")], robots_override="noindex, follow"))
    write("404.html", page(f"Page not found | {SITE}", "This page does not exist. Go to the PYQ Karo home page to practise CTET previous year questions.", 
                           f'<h1>Page not found</h1><p class="lead">This address does not exist. The link may be old or mistyped.</p><p><a class="big" href="{BASE_PATH}">Go to the home page</a></p>',
                           "404.html", robots_override="noindex"))
    today = date.today().isoformat()
    write_sitemaps([u for u in urls if u not in thin], today)
    if not NOINDEX:
        json.dump(LASTMOD, open(LASTMOD_FILE, "w"), separators=(",", ":"), sort_keys=True)
    write("robots.txt", "User-agent: *\n" + ("Disallow: /\n" if NOINDEX else f"Allow: /\nSitemap: {BASE_URL}sitemap.xml\n"))
    write("site.webmanifest", json.dumps({
        "name": "PYQ Karo: CTET previous year questions", "short_name": SITE, "id": BASE_PATH, "start_url": BASE_PATH, "scope": BASE_PATH, "display": "standalone",
        "lang": "en-IN", "background_color": "#ffffff", "theme_color": "#2f2e96", "categories": ["education"],
        "icons": [{"src": f"{BASE_PATH}assets/icon-180.png", "sizes": "180x180", "type": "image/png"}, {"src": f"{BASE_PATH}assets/icon-512.png", "sizes": "512x512", "type": "image/png"}]}, indent=1))
    sw = open(os.path.join(ROOT, "site_src", "sw.js"), encoding="utf-8").read()
    write("sw.js", sw.replace("@BASE@", BASE_PATH).replace("@VERSION@", hashlib.md5("".join(VER.values()).encode()).hexdigest()[:8])
          .replace("@CSS@", VER["style.css"]).replace("@QUIZ@", VER["quiz.js"]).replace("@APP@", VER["app.js"]))
    for frm, to in [("ctet/paper-1/", "ctet/paper-1/subject-wise/"), ("ctet/paper-2/", "ctet/paper-2/subject-wise/"), ("ctet/q/", "ctet/"),
                    ("hi/ctet/", "hi/"), ("hi/ctet/paper-1/", "hi/"), ("hi/ctet/paper-2/", "hi/"), ("hi/q/", "hi/")]:
        write(frm + "index.html", f'<!DOCTYPE html><html lang="en"><meta charset="utf-8"><title>CTET PYQs | {SITE}</title>'
              f'<link rel="canonical" href="{BASE_URL}{to}"><meta http-equiv="refresh" content="0; url={BASE_PATH}{to}">'
              f'<p><a href="{BASE_PATH}{to}">Open the page</a></p></html>\n')
    write("offline/index.html", page(f"No internet | {SITE}", "This page was not saved on your phone or computer yet.",
                                     f'<h1>No internet</h1><p class="lead">This page is not saved on your device yet. Pages and questions that you opened before still work.</p><p><a class="big" href="{BASE_PATH}practice/#topics">Go to practice</a></p><p lang="hi">इंटरनेट नहीं है। जो पेज और प्रश्न आप पहले खोल चुके हैं, वे चलेंगे।</p>',
                                     "offline/", [("Home", ""), ("No internet", "offline/")], robots_override="noindex"))
    write(".well-known/security.txt", f"Contact: {BASE_URL}contact/\nExpires: 2027-12-31T18:29:00.000Z\nPreferred-Languages: en, hi\nCanonical: {BASE_URL}.well-known/security.txt\n")
    write(".nojekyll", "")
    print(f"built {len(urls)} pages, {total} questions ({verified} double-checked), noindex={NOINDEX}")


if __name__ == "__main__":
    main()
