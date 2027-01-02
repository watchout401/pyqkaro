/* PYQ Karo: the practice page (/practice/) and the top of the home pages.
   One question at a time, topics by marks, papers, timed test, revision. English and Hindi.
   Everything is saved in this browser. Shares pk_att (answers), pk_bm (saved questions), pk_voted and pk_reset with quiz.js. */
(() => {
  const APP = document.getElementById('app'), HOME = document.getElementById('home');
  const ROOT = APP || HOME;
  if (!ROOT) return;
  const BASE = document.body.dataset.base, VER = document.body.dataset.v;
  const STATS = 'https://pyqkaro-stats.pyqkaro.workers.dev', MIN_VOTES = 20, TEST_SECONDS = 9000;

  // ---------- saved state ----------
  const mem = {};                          // what the browser refused to store (site data blocked, or full): kept until the page closes
  const load = (k, d) => { try { return JSON.parse(k in mem ? mem[k] : localStorage.getItem(k)) || d; } catch { return d; } };
  const save = (k, v) => { const s = JSON.stringify(v); try { localStorage.setItem(k, s); delete mem[k]; } catch { mem[k] = s; } };
  const drop = k => { delete mem[k]; try { localStorage.removeItem(k); } catch { } };
  const from = v => { try { if (v) sessionStorage.setItem('pk_from', v); return sessionStorage.getItem('pk_from'); } catch { return v; } };   // where the Back arrow of a set leads
  let P = load('pk_app', {});              // p paper, st stream of Paper 2, hi Hindi, fs text size, last set being practised
  let att = load('pk_att', {});            // question id -> chosen option '1'..'4' ('place|id' keys belong to quiz.js)
  let bm = load('pk_bm', {});              // question id -> {t, u, s}
  // Timed tests in progress, one for each paper, and in Paper 2 one for each subject choice: 'p/date' or '2/date/ms' -> {p, d, st, a: answers, left: seconds, i, at: last opened}
  const keyOf = (p, d, st) => p + '/' + d + (p === '2' && st ? '/' + st : '');
  const loadTests = () => {
    const l = load('pk_tests', {}), t = load('pk_test', null);          // pk_test: the only test, as saved before 28 Dec 2026
    if (t && t.p) { l[t.p + '/' + t.d] ??= Object.assign(t, { at: Date.now() }); save('pk_tests', l); drop('pk_test'); }
    for (const k in l) { const n = keyOf(l[k].p, l[k].d, l[k].st); if (n !== k) { l[n] ??= l[k]; delete l[k]; } }   // saved before 29 Dec 2026 without the subject
    return l;
  };
  let tests = loadTests(), test = null;    // test: the one that is open
  const testOf = (p, d) => tests[keyOf(p, d, P.st)];
  // The test to offer on the home page: the last one opened, but one without any answer only when there is no other.
  const lastTest = () => Object.values(tests).sort((a, b) => !!Object.keys(b.a).length - !!Object.keys(a.a).length || b.at - a.at)[0];
  // Saves the open test, with a new answer c to question k. Reads again first: another tab may have its own test, or this same one.
  // False: the test is no longer there, because it was submitted in another tab.
  function keepTest(k, c) {
    tests = loadTests();
    const id = keyOf(test.p, test.d, test.st), o = tests[id];
    if (!o && test.at) return false;
    if (o) { test.a = o.a; test.left = Math.min(test.left, o.left); }
    if (k && test.a[k] === c) delete test.a[k]; else if (k) test.a[k] = c;   // the same option again takes the answer back
    test.at = Date.now(); tests[id] = test; save('pk_tests', tests);
    return true;
  }
  const gone = () => { test = null; S.set = null; history.replaceState(null, '', '#papers'); route(); };
  const old = load('pk_last', null);       // last list page opened, written by quiz.js
  const S = { v: 'home', set: null, i: 0, ts: '', yr: '', sheet: null, q: '', ask: 0, res: null, err: 0, psg: '' };
  const keep = () => save('pk_app', P);
  if (!P.p && old) {                       // someone who used the site before this page existed: take the paper from the last page
    const m = /paper-([12])/.exec(old.u);
    if (m) { P.p = m[1]; P.st = /social-studies/.test(old.u) ? 'ss' : /mathematics|science/.test(old.u) ? 'ms' : undefined; keep(); }
  }
  const asked = new URLSearchParams(location.search).get('l');
  if (APP && asked) { P.hi = asked === 'hi'; keep(); history.replaceState(null, '', location.pathname + location.hash); }
  const HI = () => HOME ? document.documentElement.lang === 'hi' : !!P.hi;

  // ---------- words ----------
  const L = (e, h) => HI() ? h : e;
  const esc = s => String(s).replace(/[&<>"']/g, c => '&#' + c.charCodeAt() + ';');
  const N = n => n.toLocaleString('en-IN');
  const SUB = { cdp: ['Child Development & Pedagogy', 'बाल विकास और शिक्षाशास्त्र'], maths: ['Mathematics', 'गणित'], evs: ['Environmental Studies', 'पर्यावरण अध्ययन'], science: ['Science', 'विज्ञान'], sst: ['Social Studies', 'सामाजिक अध्ययन'], eng1: ['English (Language I)', 'अंग्रेज़ी (भाषा I)'], eng2: ['English (Language II)', 'अंग्रेज़ी (भाषा II)'] };
  const SHORT = { cdp: ['CDP', 'बाल विकास'], maths: ['Maths', 'गणित'], evs: ['EVS', 'पर्यावरण'], science: ['Science', 'विज्ञान'], sst: ['SST', 'सामाजिक'], eng1: ['English I', 'अंग्रेज़ी I'], eng2: ['English II', 'अंग्रेज़ी II'] };
  const MONTHS = ['Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split(' '), 'जन फ़र मार्च अप्रैल मई जून जुल अग सित अक्टू नव दिस'.split(' ')];
  const day = d => { const [y, m, a] = d.split('-'); return `${+a} ${MONTHS[+HI()][m - 1]} ${y}`; };
  const subName = k => esc(SUB[k][+HI()]);
  const IC = { home: '<path d="m3 11 9-8 9 8v9a1 1 0 0 1-1 1h-5v-7H9v7H4a1 1 0 0 1-1-1z"/>', topics: '<path d="M4 6h16M4 12h11M4 18h6"/>', papers: '<path d="M6 3h8l4 4v14H6zM14 3v4h4M9 12h6M9 16h6"/>', revise: '<path d="M4 12a8 8 0 1 0 3-6.2M4 4v5h5"/>', find: '<circle cx="11" cy="11" r="6.5"/><path d="m16 16 5 5"/>', go: '<path d="m9 5 7 7-7 7"/>', back: '<path d="m15 5-7 7 7 7"/>', x: '<path d="M6 6l12 12M18 6 6 18"/>', ok: '<path d="m5 13 4.500 4.500L19 7"/>', star: '<path d="m12 3 2.700 5.800 6.300.7-4.700 4.300 1.300 6.200L12 16.900 6.400 20l1.300-6.200L3 9.500l6.300-.7z"/>', grid: '<path d="M4 4h6v6H4zM14 4h6v6h-6zM4 14h6v6H4zM14 14h6v6h-6z"/>' };
  const ic = n => `<svg class="i" viewBox="0 0 24 24" aria-hidden="true">${IC[n]}</svg>`;
  const B = (a, v, h, c = '', x = '') => `<button type="button" data-a="${a}" data-v="${esc(v)}" class="${c}" ${x}>${h}</button>`;
  const A = (view, h, c = '', x = '') => `<a href="${link(view)}" class="${c}" ${x}>${h}</a>`;
  const on = v => `aria-pressed="${!!v}"`;
  const link = v => v === 'home' ? BASE + (HI() ? 'hi/' : '') : BASE + 'practice/' + (HOME && HI() !== !!P.hi ? '?l=' + (HI() ? 'hi' : 'en') : '') + '#' + v;   // the practice page opens in the language of the home page

  // ---------- data: an index for each paper, and the text of a paper's section when it is needed ----------
  const X = {};                            // paper -> {t: topics, p: papers, q: questions in order (newest paper first)}
  const Q = {};                            // question id -> {k, p, d, n, s, t, a, h} and, once loaded, its text
  const got = {}, idx = {};
  const json = u => fetch(BASE + 'practice/data/' + u + '?v=' + VER).then(r => { if (!r.ok) throw r.status; return r.json(); });
  function index(p) {
    return idx[p] = idx[p] || json(`index-${p}.json`).then(d => {
      d.q = [];
      for (const [date, shift, subs] of d.p) for (const s in subs) for (const [n, t, a, h] of subs[s]) {
        const k = `ctet-${date}-paper-${p}${s === 'sst' ? '-sst' : ''}-q${n}`;
        d.q.push(Q[k] = Object.assign(Q[k] || {}, { k, p, d: date, n, s, t, a, h }));
      }
      return X[p] = d;
    }).catch(e => { delete idx[p]; throw e; });
  }
  function text(k) {
    const q = Q[k], f = `${q.d}-${q.p}-${q.s}.json`;
    return got[f] = got[f] || json(f).then(d => {
      for (const n in d.q) {
        const r = d.q[n], t = Q[`ctet-${q.d}-paper-${q.p}${q.s === 'sst' ? '-sst' : ''}-q${n}`];
        if (r.c != null) { r.cx = d.c[r.c]; r.cid = f + r.c; }
        if (t) Object.assign(t, r);
      }
    }).catch(e => { delete got[f]; throw e; });
  }
  // Home page card "Or try a real question first": a new question on every visit, and after every answer.
  // Each browser starts at a random place in the list and moves on by one, so nothing repeats until the list is over.
  const TRY = document.getElementById('tryq'), TRIES = TRY ? +TRY.dataset.n : 0;
  let sample = TRY && JSON.parse(TRY.textContent);
  const enter = () => { const m = /^ctet-(\d{4}-\d\d-\d\d)-paper-([12]).*-q(\d+)$/.exec(sample.k); Q[sample.k] = Object.assign(sample, { d: m[1], p: m[2], n: +m[3] }); };
  if (sample) enter();
  function another(ok = () => true) {
    if (P.p) return mineNext();
    P.ti = (P.ti == null ? Math.floor(Math.random() * TRIES) : P.ti + 1) % TRIES; keep();
    const at = P.ti;
    return json(`try-${Math.floor(at / 10)}.json`).then(l => {
      if (!ok()) return;                   // came too late: the visitor already sees the question in the page
      const i = l.findIndex((q, i) => i >= at % 10 && att[q.k] == null);   // skip what this browser has answered
      sample = l[i < 0 ? at % 10 : i]; if (i >= 0) { P.ti = at - at % 10 + i; keep(); }
      enter();
    });
  }

  // ---------- questions of the visitor's paper ----------
  const subsOf = (p, st) => p === '1' ? ['cdp', 'maths', 'evs', 'eng1', 'eng2'] : st === 'ss' ? ['cdp', 'sst', 'eng1', 'eng2'] : st === 'ms' ? ['cdp', 'maths', 'science', 'eng1', 'eng2'] : ['cdp', 'maths', 'science', 'sst', 'eng1', 'eng2'];  // no stream chosen yet: everything
  const subs = () => subsOf(P.p, P.st);
  const topics = () => subs().flatMap(k => X[P.p].t[k].filter(r => r[3] > 0).map(([t, en, hi, m]) => ({ s: k, t, en, name: HI() ? hi : en, m })));
  const byMarks = l => l.sort((a, b) => b.m - a.m);
  const pool = f => { const l = X[P.p].q.filter(f); return HI() ? l.filter(q => q.h).concat(l.filter(q => !q.h)) : l; };  // in Hindi, questions that have Hindi text come first
  const right = (q, c) => q.a.includes(c);
  const mine = k => Q[k] && Q[k].p === P.p && X[P.p];
  const done = () => Object.keys(att).filter(k => mine(k));
  const wrong = () => done().filter(k => !right(Q[k], att[k]));
  const saved = () => Object.keys(bm).filter(k => mine(k));
  const topicName = (p, s, t) => { const r = X[p].t[s].find(r => r[0] === t); return r ? r[HI() ? 2 : 1] : SUB[s][+HI()]; };
  function mix() {                         // one unanswered question from each of the topics with the most marks
    const o = [];
    for (const r of byMarks(topics().filter(r => r.t !== 'comp'))) {
      const q = pool(q => q.s === r.s && q.t === r.t && att[q.k] == null)[0];
      if (q) o.push(q.k);
      if (o.length === 10) break;
    }
    return o.length ? o : pool(() => true).slice(0, 10).map(q => q.k);
  }

  // Home page card for someone who has chosen a paper: a random unanswered question of that paper, short and without a passage.
  const whose = () => P.p + (P.st || '');
  function mineNext(tries = 0) {
    const who = whose(), l = pool(q => subs().includes(q.s) && q.t !== 'comp' && att[q.k] == null), hin = HI() ? l.filter(q => q.h) : [];
    const from = hin.length ? hin : l;
    if (!from.length) return Promise.reject();
    const q = from[Math.floor(Math.random() * from.length)];
    const short = x => x.o && !x.cx && [x.q, x.hq || ''].every(t => t.length <= 150 && !t.includes('\n')) && x.o.concat(x.ho || []).every(o => o.length <= 60);
    return text(q.k).then(() => {
      if (who !== whose()) return;
      const fit = short(q) ? q : from.find(x => x.d === q.d && x.s === q.s && short(x));
      if (!fit && tries < 6) return mineNext(tries + 1);     // nothing short in that section: look in another paper
      sample = fit || q;
      sampleOf = who;
    });
  }
  let sampleOf = '', asking = '', fixOn = '', fixOff = '';

  // ---------- the set being practised, taken from the address: #sub/1/cdp, #topic/1/cdp/H, #paper/1/2026-03-01, #paper/1/2026-03-01/maths, #test/..., #answers/1/2026-03-01 (after a test), #mix/1, #wrong/1, #saved/1, #one/<id> ----------
  const listOf = (kind, id) => {
    const [a, b] = id.split('/');
    if (kind === 'mix') return mix();
    if (kind === 'wrong') return wrong();
    if (kind === 'saved') return saved();
    if (kind === 'sub') return pool(q => q.s === a).map(q => q.k);
    if (kind === 'topic') return pool(q => q.s === a && q.t === b).map(q => q.k);
    return X[P.p].q.filter(q => q.d === a && (b ? q.s === b : subs().includes(q.s))).map(q => q.k);
  };
  const own = { mix: 1, wrong: 1, saved: 1 };   // sets whose question list is remembered, because it changes as you answer
  function title(s) {
    const [a, b] = s.id.split('/');
    if (s.kind === 'mix') return L('10 mixed questions', '10 मिले-जुले प्रश्न');
    if (s.kind === 'wrong') return L('Fix your mistakes', 'अपनी गलतियाँ सुधारें');
    if (s.kind === 'saved') return L('Saved questions', 'सहेजे हुए प्रश्न');
    if (s.kind === 'one') return L('One question', 'एक प्रश्न');
    if (s.kind === 'sub') return SUB[a][+HI()];
    if (s.kind === 'topic') return topicName(s.p, a, b);
    return (b && SUB[b] ? SHORT[b][+HI()] + ', ' : '') + L(`Paper ${s.p}, ${day(a)}`, `पेपर ${s.p}, ${day(a)}`) + shiftOf(s.p, a);
  }
  // A paper has 150 questions, in sections of 30 (Social Studies 60). Some are left out of the site, and some whole sections.
  const PART = k => k === 'sst' ? 60 : 30;
  const paperRow = (p, d) => X[p].p.find(r => r[0] === d);
  const parts = (p, d) => { const r = paperRow(p, d); return r ? subs().filter(k => r[2][k]) : []; };
  const inPart = (p, d, k) => X[p].q.filter(q => q.d === d && q.s === k);
  function missing(p, d, sec) {
    const r = paperRow(p, d); if (!r) return '';
    const n = sec ? (r[2][sec] || []).length : size(r), all = sec ? PART(sec) : 150, gone = sec || p === '2' && !P.st ? [] : subs().filter(k => !r[2][k]);
    if (n >= all) return '';
    return (sec ? L(`${n} of this section’s ${all} questions are here.`, `इस भाग के ${all} में से ${n} प्रश्न यहाँ हैं।`) : L(`${n} of this paper’s ${all} questions are here.`, `इस पेपर के ${all} में से ${n} प्रश्न यहाँ हैं।`)) + ' '
      + (gone.length ? L(`This paper’s ${gone.map(k => SUB[k][0]).join(', ')} section${gone.length > 1 ? 's are' : ' is'} not on the site. `, `इस पेपर का ${gone.map(k => SUB[k][1]).join(', ')} भाग साइट पर नहीं है। `) : '')
      + L('Questions are left out mostly because their text or figures did not come out clearly from the official paper.', 'प्रश्न ज़्यादातर इसलिए छोड़े गए हैं कि आधिकारिक पेपर से उनका पाठ या चित्र साफ़ नहीं निकला।');
  }
  const shiftOf = (p, d) => { const r = X[p] && X[p].p.find(r => r[0] === d); return r && r[1] ? L(` (${r[1]})`, r[1] === 'Morning' ? ' (सुबह)' : ' (शाम)') : ''; };
  const given = k => S.set && S.set.re ? S.set.re[k] : att[k];
  const count = s => s.ks.filter(k => (s.re ? s.re[k] : att[k]) != null).length;
  const T = () => S.set && S.set.kind === 'test' && !S.set.end ? test : null;
  function remember() {
    const s = S.set;
    if (!s || s.end || s.kind === 'one' || s.kind === 'test' || s.kind === 'answers') return;
    P.last = { kind: s.kind, id: s.id, p: s.p, st: P.st, i: S.i, n: s.ks.length, c: count(s), d: Date.now() };
    if (own[s.kind]) { P.last.ks = s.ks; if (s.re) P.last.re = s.re; }
    keep();
  }
  function open(kind, p, id, opt) {
    const l = P.last, same = l && l.kind === kind && l.id === id && l.p === p && opt !== 'new';
    if (kind === 'test') {
      test = testOf(p, id);
      if (test) test.st = P.st; else test = { p, d: id, st: P.st, a: {}, left: TEST_SECONDS, i: 0 };
      if (!keepTest()) return gone();
      tick.at = Date.now();
    }
    const ks = (kind === 'one' ? [id] : same && l.ks || listOf(kind, id)).filter(k => Q[k]);
    S.set = { kind, id, p, ks };
    if (kind === 'wrong') S.set.re = same && l.re || {};
    if (kind === 'answers') S.set.re = P.res && P.res.p === p && P.res.d === id && (P.res.st || P.st) === P.st ? P.res.a : att;
    const next = ks.findIndex(k => given(k) == null);
    S.i = kind === 'test' ? test.i : kind === 'answers' ? 0 : same ? Math.min(l.i, ks.length - 1) : next < 0 || kind === 'saved' ? 0 : next;
    if (kind === 'test') ks.forEach(k => text(k).catch(() => { }));   // whole paper now, so the test goes on if the network drops
    if (opt) history.replaceState(null, '', `#${kind}/${p}${id ? '/' + id : ''}`);
    S.v = 'practice'; if (own[kind] || same) remember();   // other sets are remembered from the first answer or step
  }

  // ---------- "X% of people chose this", one vote for each question in a browser ----------
  const ST = {};
  function api(path, opts = {}) {
    const c = new AbortController(); setTimeout(() => c.abort(), 5000);
    return fetch(STATS + path, Object.assign(opts, { signal: c.signal })).then(r => { if (!r.ok) throw 0; return r.json(); });
  }
  const showStats = k => { if (S.v === 'practice' && S.set && S.set.ks[S.i] === k || HOME && sample && sample.k === k) draw(HOME ? { why: 1 } : {}); };
  function vote(k, c) {
    api('/vote', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ id: k, o: +c }) })
      .then(d => { ST[k] = d.c; showStats(k); }).catch(() => { });
  }
  function stats(k) {
    if (k in ST) return;
    ST[k] = null;
    api('/stats?ids=' + encodeURIComponent(k)).then(d => { if (d[k]) { ST[k] = d[k]; showStats(k); } }).catch(() => { });
  }
  const pct = (k, n) => { const c = ST[k]; if (!c || c.length !== 4) return null; const t = c[0] + c[1] + c[2] + c[3]; return t < MIN_VOTES ? null : Math.round(c[n - 1] * 100 / t); };
  function statLine(q, c) {
    const v = ST[q.k]; if (!v || v.length !== 4) return '';
    const t = v[0] + v[1] + v[2] + v[3]; if (!t) return '';
    if (t < MIN_VOTES) return L(`${N(t)} ${t === 1 ? 'person has' : 'people have'} answered this so far. Percentages appear after ${MIN_VOTES} answers.`, `अब तक ${N(t)} ${t === 1 ? 'व्यक्ति ने' : 'लोगों ने'} यह प्रश्न हल किया। ${MIN_VOTES} उत्तर होने पर प्रतिशत दिखेगा।`);
    const r = Math.round([...q.a].reduce((x, a) => x + v[a - 1], 0) * 100 / t), m = pct(q.k, c);
    return (right(q, c) ? L(`${r}% of people chose the correct answer.`, `${r}% लोगों ने सही उत्तर चुना।`)
      : L(`${m}% of people also chose this wrong option. ${r}% got it right.`, `${m}% लोगों ने भी यही गलत विकल्प चुना। ${r}% ने सही उत्तर चुना।`)) + L(` (${N(t)} answers)`, ` (${N(t)} उत्तर)`);
  }

  // ---------- pieces of the page ----------
  const nav = () => [['home', L('Home', 'होम')], ['topics', L('Topics', 'टॉपिक')], ['papers', L('Papers', 'पेपर')], ['revise', L('Revise', 'दोहराएँ')]];
  const badge = v => { const n = v === 'revise' && X[P.p] ? wrong().length : 0; return n ? `<span class="dot nm" aria-label="${L(n + ' wrong answers', n + ' गलत उत्तर')}">${n > 99 ? '99+' : n}</span>` : ''; };
  const cur = v => S.v === v ? 'aria-current="page"' : '';
  // Both papers side by side: in the header on wide screens, at the top of the page on phones.
  const papers = c => `<div class="pp2 ${c}" role="group" aria-label="${L('Your paper', 'आपका पेपर')}">${['1', '2'].map(p => B('paper', p, `${L('Paper', 'पेपर')} ${p}`, '', on(P.p === p))).join('')}</div>`;
  const head = () => `<header class="top"><div class="wrap">${A('home', 'PYQ<i>Karo</i>', 'logo')}${P.p ? `<nav>${nav().map(([v, l]) => A(v, l + badge(v), '', cur(v))).join('')}</nav>${papers('inhead')}${B('sheet', 'search', ic('find'), 'tb', `aria-label="${L('Search', 'खोजें')}"`)}` : ''}${B('lang', '', HI() ? 'EN' : 'हिंदी', 'tb', `lang="${HI() ? 'en' : 'hi'}"`)}</div></header>`;
  const tabs = () => P.p ? `<nav class="tabs">${nav().map(([v, l]) => A(v, ic(v) + l + badge(v), '', cur(v))).join('')}</nav>` : '';
  const row = (view, t, r, bar) => `<${view ? `a href="${link(view)}"` : 'div'} class="row"><b>${t}</b><span class="mu sm nm">${r}</span>${view ? ic('go') : ''}${bar || ''}</${view ? 'a' : 'div'}>`;
  const brow = (a, v, t, r) => B(a, v, `<b>${t}</b><span class="mu sm nm">${r}</span>${ic('go')}`, 'row');
  const bar = (p, c = '') => `<span class="t ${c}"><i style="width:${Math.max(p, p ? 2 : 0)}%"></i></span>`;
  const topicRow = (r, max) => row(`topic/${P.p}/${r.s}/${r.t}`, esc(r.name + (/^eng/.test(r.s) && !S.ts ? `, ${SHORT[r.s][+HI()]}` : '')), r.m.toFixed(1) + ' ' + L('marks', 'अंक'), bar(r.m / max * 100));
  const source = q => `${SHORT[q.s][+HI()]}, ${day(q.d)}, ${L('Paper', 'पेपर')} ${q.p}, Q${q.n}`;
  // Question text; q.u is the word that is underlined in the paper.
  const words = (q, hq) => { const s = esc(hq || q.q), u = !hq && q.u && esc(q.u), i = u ? s.lastIndexOf(u) : -1; return i < 0 ? s : `${s.slice(0, i)}<u>${u}</u>${s.slice(i + u.length)}`; };
  function options(q, c, blind, brief, all) {   // brief: once answered, only the chosen and the right option
    const o = HI() && q.ho || q.o, shown = !blind && (all || c != null);   // all: show the right option even if none was chosen
    return o.map((x, j) => {
      const n = String(j + 1), cl = blind ? (c === n ? 'se' : '') : shown ? (right(q, n) ? 'ok' : c === n ? 'no' : '') : '', p = shown ? pct(q.k, n) : null;
      if (brief && shown && !cl) return '';
      const inner = `<b>${n}</b><span>${esc(x)}</span>${p != null ? `<em class="nm">${p}%</em>` : ''}${cl === 'ok' ? ic('ok') : cl === 'no' ? ic('x') : ''}`;
      return shown ? `<div class="o ${cl}${p != null ? ' hasp' : ''}"${p != null ? ` style="--p:${p}%"` : ''}>${inner}</div>` : `<button type="button" data-a="pick" data-v="${q.k}:${n}" class="o ${cl}" ${blind ? on(c === n) : ''}>${inner}</button>`;
    }).join('');
  }
  function why(q, c, all) {
    if (c == null && !all) return '';
    const y = c != null && right(q, c), e = HI() && q.he || q.e, s = c == null ? '' : statLine(q, c), a = [...q.a].join(L(' or ', ' या '));
    return `<div class="why ${y ? 'ok' : 'no'}" role="status"><h2>${y ? L('Correct', 'सही जवाब') : (c == null ? L('Not answered. ', 'आपने इसे छोड़ा था। ') : L('Not quite. ', '')) + L(`The answer is option ${a}`, `सही उत्तर विकल्प ${a} है`)}</h2><p>${e ? esc(e) : L('This is the official answer from CBSE’s final key.', 'यह CBSE की अंतिम उत्तर कुंजी का उत्तर है।')}</p>${q.r ? `<p class="mu sm">${L('Our own check does not fully agree with CBSE’s key here. This question is under review.', 'हमारी जाँच CBSE की कुंजी से पूरी तरह सहमत नहीं है। यह प्रश्न समीक्षा में है।')}</p>` : ''}<p class="mu sm vs">${s}</p></div>`;
  }
  const numbers = () => { const a = done().length, w = wrong().length; return `<div class="nums nm"><div><b>${N(a)}</b>${L('answered', 'किए')}</div><div><b class="gd">${N(a - w)}</b>${L('right', 'सही')}</div><div><b class="bd">${N(w)}</b>${L('wrong', 'गलत')}</div></div>`; };
  const clock = t => [t.left / 3600 | 0, (t.left % 3600) / 60 | 0, t.left % 60 | 0].map(x => String(x).padStart(2, '0')).join(':');
  const choose = () => `<div class="two">${B('paper', 1, `<span><b>${L('Paper 1', 'पेपर 1')}</b>${L('To teach Classes 1 to 5', 'कक्षा 1 से 5 पढ़ाने के लिए')}</span>${ic('go')}`)}${B('paper', 2, `<span><b>${L('Paper 2', 'पेपर 2')}</b>${L('To teach Classes 6 to 8', 'कक्षा 6 से 8 पढ़ाने के लिए')}</span>${ic('go')}`)}</div>`;
  const seg = (a, l) => `<div class="seg">${l.map(([v, x, o]) => B(a, v, x, '', on(o))).join('')}</div>`;
  const stream = () => P.p === '2' ? seg('stream', [['ms', L('Maths & Science', 'गणित व विज्ञान'), P.st === 'ms'], ['ss', L('Social Studies', 'सामाजिक अध्ययन'), P.st === 'ss']]) : '';
  const tryCard = t => `<div class="try qz"><div class="body"><p class="mu sm">${t}</p><h2 tabindex="-1"${HI() && !sample.hq ? ' lang="en"' : ''}>${words(sample, HI() && sample.hq)}</h2>${options(sample, att[sample.k], false, true)}${why(sample, att[sample.k])}</div>${att[sample.k] != null ? B('more', '', L('Next question', 'अगला प्रश्न'), 'big') : B('more', '', L('Another question', 'दूसरा प्रश्न'), 'big g')}</div>`;
  function palette() {
    const s = S.set, t = T(), [d, sec] = s.id.split('/'), real = s.kind === 'paper' || s.kind === 'answers' || t, note = real ? missing(s.p, d, sec) : '', many = s.ks.length > 12 && new Set(s.ks.map(k => Q[k].s)).size > 1;
    const b = i => { const k = s.ks[i], a = t ? t.a[k] : given(k); return B('jump', i, real ? Q[k].n : i + 1, (a == null ? '' : t ? 'se' : right(Q[k], a) ? 'ok' : 'no') + (i === S.i ? ' cu' : '')); };
    const all = s.ks.map((k, i) => i);
    const g = many ? [...new Set(s.ks.map(k => Q[k].s))].map(x => `<h3>${s.kind === 'paper' ? A(`paper/${s.p}/${d}/${x}`, subName(x) + ic('go')) : subName(x)}</h3><div class="gr nm">${all.filter(i => Q[s.ks[i]].s === x).map(b).join('')}</div>`).join('') : `<div class="gr nm">${all.map(b).join('')}</div>`;
    return (t ? `<div class="end">${B('away', '', L('Pause and leave', 'रोककर जाएँ'), 'big g')}${B('finish', '', L('Submit test', 'टेस्ट जमा करें'), 'big')}</div>` : '') + (note ? `<p class="mu sm">${note}</p>` : '') + g;
  }

  // Sections of the paper being practised, above the question: tap one to do only its questions.
  function sections() {
    const s = S.set; if (s.kind !== 'paper') return '';
    const [d, sec] = s.id.split('/'), l = parts(s.p, d); if (l.length < 2) return '';
    const c = (id, t, ks) => A(`paper/${s.p}/${d}${id && '/' + id}`, `${t} <span class="nm">${ks.filter(q => att[q.k] != null).length}/${ks.length}</span>`, '', id === (sec || '') ? 'aria-current="page"' : '');
    return `<nav class="secs" aria-label="${L('Sections of this paper', 'इस पेपर के भाग')}"><div class="wrap">${l.map(k => c(k, SHORT[k][+HI()], inPart(s.p, d, k))).join('')}${c('', L('Full paper', 'पूरा पेपर'), l.flatMap(k => inPart(s.p, d, k)))}</div></nav>`;
  }

  // ---------- pages ----------
  const wait = () => S.err ? `<div class="wrap note1"><p>${L('This did not load. Check your internet connection.', 'यह लोड नहीं हुआ। अपना इंटरनेट जाँचें।')}</p>${B('retry', '', L('Try again', 'फिर कोशिश करें'), 'big')}</div>` : `<div class="wrap note1 mu" role="status">${L('Loading…', 'लोड हो रहा है…')}</div>`;
  const frame = (h, pick) => `${head()}<div class="scr"><div class="wrap">${pick && P.p ? papers('inpage') : ''}${h}</div></div>${tabs()}`;
  const V = {
    topics() {
      const ks = subs(); if (!ks.includes(S.ts)) S.ts = '';
      const all = byMarks(topics()), l = S.ts ? all.filter(r => r.s === S.ts) : all.filter(r => r.t !== 'comp').slice(0, 16);
      return frame(`<h1 class="h1">${L('What to study first', 'पहले क्या पढ़ें')}</h1><p class="mu">${L('Average marks each topic carries in one paper, 2018 to 2026. Tap a topic to practise it.', '2018 से 2026 तक एक पेपर में हर टॉपिक के औसत अंक। अभ्यास के लिए टॉपिक दबाएँ।')}</p>${stream()}<div class="chips">${B('ts', '', L('Most marks', 'सबसे ज़्यादा अंक'), '', on(!S.ts))}${ks.map(k => B('ts', k, SHORT[k][+HI()], '', on(S.ts === k))).join('')}</div><div class="rows tg">${l.map(r => topicRow(r, l[0].m)).join('')}</div><p class="after"><a class="lnk" href="${BASE}ctet/paper-${P.p}/weightage/">${L('Full weightage table', 'पूरी वेटेज तालिका (अंग्रेज़ी में)')}</a></p>`, 1);
    },
    papers() {
      const p = P.p, by = {};                // questions of every paper that are in the visitor's subjects
      for (const q of X[p].q) if (subs().includes(q.s)) ((by[q.d] ??= {})[q.s] ??= []).push(q);
      const tally = l => { const a = l.filter(q => att[q.k] != null); return [a.length, a.filter(q => right(q, att[q.k])).length]; };
      const all = d => Object.values(by[d]).flat(), some = p === '2' && !P.st;
      // The December 2022 exam ran on computers in many shifts; every other exam has one paper a day.
      const group = r => r[1] ? 'dec' : r[0] < '2022' ? 'old' : r[0].slice(0, 4);
      const names = { dec: L('Dec 2022', 'दिस 2022'), old: L('2018 to 2021', '2018 से 2021') };
      const g = {}, order = [];
      for (const r of X[p].p) if (by[r[0]]) { const k = group(r); if (!g[k]) { g[k] = []; order.push(k); } g[k].push(r); }
      if (!g[S.yr]) S.yr = '';
      const card = ([d]) => {
        const l = all(d), [n, ok] = tally(l), here = testOf(p, d);
        return `<article class="paper"><header><h3>${day(d)}</h3>${d === X[p].p[0][0] ? `<span class="lat">${L('Latest', 'सबसे नया')}</span>` : ''}<p class="mu sm nm">${n ? L(`${n} of ${l.length} done, ${ok} right`, `${l.length} में से ${n} हुए, ${ok} सही`) : some ? '' : L(`${l.length} of 150 questions`, `150 में से ${l.length} प्रश्न`)}</p></header>${n ? bar(n / l.length * 100, 'd') : ''}
<div class="ps" role="group" aria-label="${L('Practise one section', 'एक भाग का अभ्यास')}">${parts(p, d).map(k => { const m = tally(by[d][k])[0], z = by[d][k].length; return A(`paper/${p}/${d}/${k}`, `${SHORT[k][+HI()]} <span class="nm">${m ? m + '/' : ''}${z}</span>`, m === z ? 'fin' : ''); }).join('')}</div>
<footer>${A(`paper/${p}/${d}`, n && n < l.length ? L('Continue', 'जारी रखें') : L('Practise', 'अभ्यास करें'), 'go1')}${A(`test/${p}/${d}`, here ? L('Continue test', 'टेस्ट जारी रखें') : L('Timed test', 'टेस्ट दें'), 'go2')}<a class="go3" href="${BASE}ctet/${d}-paper-${p}/pdf/">PDF</a></footer></article>`;
      };
      const tile = ([d]) => { const l = all(d), n = tally(l)[0]; return B('sheet', 'pp:' + d, `<b>${day(d)}</b><span class="mu nm">${n ? `${n}/${l.length} ${L('done', 'हुए')}` : `${l.length} ${L('questions', 'प्रश्न')}`}</span>${n ? bar(n / l.length * 100, 'd') : ''}`); };
      const block = k => `<section class="sec"><h2>${k === 'dec' ? L('December 2022 exam', 'दिसंबर 2022 की परीक्षा') : names[k] || k}</h2>${k === 'dec'
        ? `<p class="mu sm">${L(`Held on computers in ${g[k].length} shifts, from ${day(g[k].at(-1)[0])} to ${day(g[k][0][0])}. Tap a date to choose a section, a timed test or the PDF.`, `कंप्यूटर पर ${g[k].length} शिफ़्टों में हुई, ${day(g[k].at(-1)[0])} से ${day(g[k][0][0])} तक। भाग, टेस्ट या PDF चुनने के लिए तारीख दबाएँ।`)}</p><div class="tiles">${g[k].map(tile).join('')}</div>`
        : `<div class="pcs">${g[k].map(card).join('')}</div>`}</section>`;
      const l = P.last, go = l && l.kind === 'paper' && l.p === p && (l.c || 0) < l.n && by[l.id.split('/')[0]]
        ? `<a class="rsm" href="${link(`paper/${p}/${l.id}`)}"><span><b>${esc(title(l))}</b>${L(`Question ${l.i + 1} of ${l.n}`, `प्रश्न ${l.i + 1} / ${l.n}`)}</span><em>${L('Continue', 'जारी रखें')}</em></a>` : '';
      return frame(`<h1 class="h1">${L(`Paper ${p} question papers`, `पेपर ${p} के प्रश्न पत्र`)}</h1><p class="mu">${L('Tap a section to solve only that part, or do the whole paper. In the exam: 150 questions, 2 hours 30 minutes, no negative marking.', 'केवल एक भाग हल करने के लिए उसे दबाएँ, या पूरा पेपर करें। परीक्षा में: 150 प्रश्न, 2 घंटे 30 मिनट, गलत उत्तर पर अंक नहीं कटते।')}</p>${some ? `<p class="pick2"><b>${L('Choose your subject in Paper 2', 'पेपर 2 में अपना विषय चुनें')}</b></p>` : ''}${stream()}${go}<div class="chips" role="group" aria-label="${L('Exam year', 'परीक्षा का साल')}">${[['', L('All', 'सभी')], ...order.map(k => [k, names[k] || k])].map(([k, t]) => B('yr', k, t, '', on(S.yr === k))).join('')}</div>${order.filter(k => !S.yr || k === S.yr).map(block).join('')}`, 1);
    },
    revise() {
      const w = wrong().length, s = saved().length, n = done().length;
      return frame(`<div class="narrow"><h1 class="h1">${L('Revise', 'दोहराएँ')}</h1>${numbers()}<div class="rows gap">${row(w ? `wrong/${P.p}/new` : '', L('Wrong answers', 'गलत उत्तर'), w)}${row(s ? `saved/${P.p}/new` : '', L('Saved questions', 'सहेजे हुए प्रश्न'), s)}</div>${n || s ? `${n ? `<section class="sec"><h2>${L('Right answers by subject', 'विषय के अनुसार सही उत्तर')}</h2><div class="rows">${subsOf(P.p, '').map(k => { const a = done().filter(x => Q[x].s === k), g = a.filter(x => right(Q[x], att[x])).length; return a.length ? row(`sub/${P.p}/${k}`, subName(k), `${g} / ${a.length}`, bar(g / a.length * 100, 'd')) : ''; }).join('')}</div></section>` : ''}` : `<p class="mu after">${L('Wrong answers collect here on their own. Tap the star on a question to save it.', 'गलत उत्तर यहाँ अपने-आप आते हैं। प्रश्न सहेजने के लिए तारा दबाएँ।')}</p>${A(`mix/${P.p}/new`, L('Start 10 questions', '10 प्रश्न शुरू करें'), 'big')}`}${Object.keys(att).length || Object.keys(bm).length || Object.keys(tests).length ? `<p class="after">${S.ask ? `${L('Clear every answer, score and saved question on this site? This cannot be undone.', 'इस साइट के सभी उत्तर, स्कोर और सहेजे प्रश्न हटाएँ? यह वापस नहीं आएगा।')}<br>${B('reset', '', L('Yes, clear', 'हाँ, हटाएँ'), 'lnk bad')} &nbsp; ${B('ask', 0, L('Keep them', 'रहने दें'), 'lnk')}` : B('ask', 1, L('Clear all my answers', 'मेरे सभी उत्तर हटाएँ'), 'lnk')}</p>` : ''}<p class="mu sm after">${L('Saved only in this browser.', 'केवल इसी ब्राउज़र में सहेजा जाता है।')}</p></div>`, 1);
    },
    practice() {
      const s = S.set;
      if (!s.ks.length) return frame(`<div class="note1"><p>${L('There are no questions here yet.', 'यहाँ अभी कोई प्रश्न नहीं है।')}</p>${A(`mix/${P.p}/new`, L('Start 10 questions', '10 प्रश्न शुरू करें'), 'big')}</div>`);
      if (s.end) return result(s);
      const all = s.kind === 'answers', q = Q[s.ks[S.i]], t = T(), c = t ? t.a[q.k] : given(q.k), n = s.ks.length, last = S.i === n - 1, did = t ? Object.keys(t.a).length : count(s);
      let main = wait();
      if (q.o) {
        if (!t && c != null) stats(q.k);
        const hq = HI() && q.hq;
        const real = s.kind === 'paper' || all || t, o = HI() && q.ho || q.o, most = Math.max(...o.map(x => x.length)), txt = hq || q.q;
        main = `<div class="wrap pr${q.cx ? ' haspsg' : ''}" style="--fs:${P.fs || 1}">${q.cx ? `<details class="psg" ${S.psg === q.cid ? '' : 'open'} data-c="${q.cid}"><summary>${q.cx.v ? L('Read the poem', 'कविता पढ़ें') : L('Read the passage', 'गद्यांश पढ़ें')}</summary><div lang="en">${esc(q.cx.p)}</div></details>` : ''}<article class="qz">${B('up', '', `<span${HI() && !hq ? ' lang="en"' : ''}><b>${real ? `Q${q.n}. ` : ''}${esc(txt.replace(/\s+/g, ' ').slice(0, 220))}</b></span>`, 'mini', `tabindex="-1" aria-hidden="true"`)}${real ? '' : `<p class="mu sm">${source(q)}</p>`}<h1 tabindex="-1" class="${txt.length > 170 ? 'long' : ''}"${HI() && !hq ? ' lang="en"' : ''}>${real ? `<span class="qn nm">Q${q.n}.</span> ` : ''}${words(q, hq)}</h1>${HI() && !hq ? '<p class="mu sm">यह प्रश्न अभी केवल अंग्रेज़ी में है।</p>' : ''}<div class="ops${most <= 9 ? ' o2' : most <= 32 && !q.cx ? ' o4' : ''}">${options(q, c, !!t, false, all)}</div>${t ? '' : why(q, c, all)}</article><aside class="side pal">${palette()}</aside></div>`;
      }
      return `<header class="ptop"><div class="wrap">${B('leave', '', ic('back'), '', `aria-label="${L('Back', 'वापस')}"`)}<div class="tt"><b>${esc(title(s.kind === 'paper' ? { ...s, id: s.id.split('/')[0] } : s))}</b><span class="mu sm nm"><i>${L('Question ', 'प्रश्न ')}</i>${S.i + 1}${L(' of ', ' / ')}${n}<i class="${t ? '' : 'an'}">, ${L(`${did} answered`, `${did} किए`)}</i></span></div>${t ? `<span class="clock nm" aria-label="${L('Time left', 'बचा समय')}">${clock(t)}</span>` : ''}${B('sheet', 'set', 'Aa', '', `aria-label="${L('Language and text size', 'भाषा और अक्षर का आकार')}"`)}${B('sheet', 'list', ic('grid'), 'ls', `aria-label="${L('All questions', 'सभी प्रश्न')}"`)}</div></header><div class="pbar"><i style="width:${did / n * 100}%"></i></div>${sections()}
<div class="scr split">${main}</div>
<div class="pf"><div class="wrap">${B('step', -1, ic('back'), 'sq', `aria-label="${L('Previous question', 'पिछला प्रश्न')}" ${S.i ? '' : 'disabled'}`)}${B('star', q.k, ic('star'), 'sq', on(bm[q.k]) + ` aria-label="${L('Save question', 'प्रश्न सहेजें')}" ${q.o ? '' : 'disabled'}`)}${last ? B('finish', '', t ? L('Submit test', 'टेस्ट जमा करें') : L('Finish', 'समाप्त'), 'big') : B('step', 1, all || c != null ? L('Next', 'अगला') : L('Skip', 'छोड़ें'), 'big' + (all || c != null ? '' : ' g'))}</div></div>`;
    }
  };
  const size = r => subs().reduce((n, k) => n + (r[2][k] || []).length, 0);
  function result(s) {
    const at = s.res || s.re || att, g = s.ks.filter(k => at[k] != null && right(Q[k], at[k])), w = s.ks.filter(k => at[k] != null && !right(Q[k], at[k])), left = s.ks.length - g.length - w.length, ss = [...new Set(s.ks.map(k => Q[k].s))];
    const [d, sec] = s.kind === 'paper' || s.kind === 'answers' || s.res ? s.id.split('/') : [], ps = sec ? parts(s.p, d) : [], next = ps.slice(ps.indexOf(sec) + 1).concat(ps).find(k => k !== sec && inPart(s.p, d, k).some(q => att[q.k] == null));
    return frame(`<div class="res"><h1 tabindex="-1">${esc(title(s))}</h1><p class="n nm">${g.length}/${s.ks.length}</p><p>${L(`${g.length} right, ${w.length} wrong, ${left} not answered.`, `${g.length} सही, ${w.length} गलत, ${left} छोड़े।`)}</p>${ss.length > 1 ? `<div class="rows">${ss.map(x => { const l = s.ks.filter(k => Q[k].s === x), n = l.filter(k => g.includes(k)).length; return row(d ? `paper/${s.p}/${d}/${x}` : '', subName(x), `${n} / ${l.length}`, bar(n / l.length * 100, 'd')); }).join('')}</div>` : ''}${next ? A(`paper/${s.p}/${d}/${next}`, L('Next section: ', 'अगला भाग: ') + SHORT[next][+HI()], 'big') : ''}${w.length ? A(`wrong/${P.p}/new`, L('Fix your mistakes', 'गलतियाँ सुधारें'), 'big' + (next ? ' g' : '')) : ''}${s.res || s.kind === 'answers' ? A(`answers/${s.p}/${s.id}`, L('See every answer', 'सभी उत्तर देखें'), 'big g') : left ? B('unanswered', '', L('Go to unanswered questions', 'छूटे हुए प्रश्नों पर जाएँ'), 'big g') : ''}${A(`mix/${P.p}/new`, L('10 new questions', '10 नए प्रश्न'), 'big' + (w.length || next ? ' g' : ''))}${A('home', L('Go to home', 'होम पर जाएँ'), 'big g')}</div>`);
  }

  // ---------- home page top ----------
  const kw = () => `<h1 class="kw">${ROOT.dataset.h1}</h1>`;   // the same for every visitor; what is theirs comes under it
  function home() {
    if (!P.p) return `<div class="cols2 new"><div>${kw()}<h2 class="hh">${ROOT.dataset.h2}</h2>${choose()}<p class="hp">${L('We remember your choice. You can change it any time.', 'हम आपकी पसंद याद रखेंगे। कभी भी बदल सकते हैं।')}</p></div>${tryCard(L('Or try a real question first', 'या पहले एक असली प्रश्न आज़माएँ'))}</div>`;
    if (!X[P.p]) return S.err ? wait() : '';
    const w = wrong().length, tp = byMarks(topics().filter(r => r.t !== 'comp')).slice(0, 5), l = P.last && X[P.last.p] && P.last.n ? P.last : null;
    // the most recent place: a timed test in progress, a set here, or a list page
    let go;
    const more = A(`mix/${P.p}/new`, L('10 new questions', '10 नए प्रश्न'), 'al');
    const cont = (t, sub, done, href) => `<p class="hp">${L('Continue where you stopped', 'जहाँ छोड़ा था वहीं से')}</p><h2 class="hh">${esc(t)}</h2><p class="hp nm">${sub}</p>${done == null ? '<div class="sp"></div>' : `<div class="track"><i style="width:${done * 100}%"></i></div>`}<a class="big" href="${esc(href)}">${L('Continue', 'जारी रखें')}</a>${more}`;
    const t = lastTest();
    if (t && X[t.p]) go = cont(L('Timed test, ', 'टेस्ट, ') + title({ kind: 'paper', id: t.d, p: t.p }), (t.p === '2' && t.st ? (t.st === 'ss' ? L('Social Studies', 'सामाजिक अध्ययन') : L('Maths &amp; Science', 'गणित व विज्ञान')) + ', ' : '') + L(`${clock(t)} left`, `${clock(t)} बाकी`), null, link(`test/${keyOf(t.p, t.d, t.st)}`));
    else if (l && !(old && old.d > l.d)) go = cont(title(l), L(`Question ${l.i + 1} of ${N(l.n)}`, `प्रश्न ${l.i + 1} / ${N(l.n)}`), l.c == null ? null : l.c / l.n, link([l.kind, l.p, l.id].filter(Boolean).join('/')));
    else if (old && old.u) go = cont(old.t, L(`You stopped at question ${old.n}`, `आप प्रश्न ${old.n} पर रुके थे`), null, old.u);
    else go = `<h2 class="hh">${L('Start with 10 questions', '10 प्रश्नों से शुरू करें')}</h2><p class="hp">${L('One from each of the topics that carry the most marks.', 'सबसे ज़्यादा अंकों वाले हर टॉपिक से एक।')}</p><div class="sp"></div>${A(`mix/${P.p}/new`, L('Start now', 'अभी शुरू करें'), 'big')}`;
    const np = X[P.p].p[0], me = whose();
    if (fixOn !== me && fixOff !== me) { if (w) fixOn = me; else fixOff = me; }   // decided once, so an answer in the card does not push the page down
    if (sampleOf !== me && asking !== me) {
      asking = me;
      mineNext().catch(() => { sampleOf = me; sample = null; }).then(() => { if (asking === me) asking = ''; draw(); });
    }
    const latest = B('sheet', 'pp:' + np[0], L(`Latest paper: ${day(np[0])}, ${size(np)} questions`, `नया पेपर: ${day(np[0])}, ${size(np)} प्रश्न`), 'al');
    const side = sampleOf === me && !sample ? '' : sampleOf === me ? tryCard(L('A question from your paper', 'आपके पेपर का एक प्रश्न')) : `<div class="try mu"><div class="body">${L('Loading…', 'लोड हो रहा है…')}</div></div>`;
    const mineNow = `${fixOn === me && w ? A(`wrong/${P.p}/new`, `${ic('revise')}<span><b>${L(`${w} wrong ${w > 1 ? 'answers' : 'answer'} to fix`, `${w} गलत उत्तर सुधारें`)}</b>${L('Try them again until they are right', 'सही होने तक दोबारा करें')}</span>${ic('go')}`, 'fix') : ''}<div class="cols"><section class="sec"><h2>${L('Practise a subject', 'विषय चुनें')}</h2>${stream()}<div class="rows">${subs().map(k => { const n = done().filter(x => Q[x].s === k).length; return row(`sub/${P.p}/${k}`, subName(k), n ? L(n + ' done', n + ' हुए') : N(X[P.p].q.filter(q => q.s === k).length)); }).join('')}</div></section><section class="sec"><h2>${L('Topics with the most marks', 'सबसे ज़्यादा अंकों वाले टॉपिक')}</h2><div class="rows">${tp.map(r => topicRow(r, tp[0].m)).join('')}</div>${A('topics', L('See all topics', 'सभी टॉपिक देखें'), 'lnk')}</section></div>`;
    MINE.innerHTML = mineNow;
    return `<div class="cols2"><div class="go">${papers('inpage')}${kw()}${go}</div>${side}<div class="work"><h2>${L('Your work so far', 'अब तक आपका काम')}</h2>${numbers()}${latest}</div></div>`;
  }

  // ---------- sheets ----------
  function sheet() {
    const s = S.sheet; if (!s) return '';
    let t, h;
    if (s === 'paper') {
      t = L('Your paper', 'आपका पेपर');
      h = seg('paper', [[1, L('Paper 1', 'पेपर 1'), P.p === '1'], [2, L('Paper 2', 'पेपर 2'), P.p === '2']]) + (P.p === '2' ? `<p><b>${L('Your subject in Paper 2', 'पेपर 2 में आपका विषय')}</b></p>` + stream() : '') + (P.p === '2' && !P.st ? '' : B('sheet', '', L('Done', 'हो गया'), 'big'));
    } else if (s === 'set') {
      t = L('Reading options', 'पढ़ने के विकल्प');
      const f = P.fs || 1;
      h = `<p><b>${L('Language', 'भाषा')}</b></p>` + seg('lang', [['0', 'English', !HI()], ['1', 'हिंदी', HI()]]) + `<p><b>${L('Text size', 'अक्षर का आकार')}</b></p>` + seg('fs', [[1, L('Normal', 'सामान्य'), f === 1], [1.15, L('Large', 'बड़ा'), f === 1.15], [1.32, L('Largest', 'सबसे बड़ा'), f === 1.32]]);
    } else if (s === 'submit') {
      const n = S.set.ks.filter(k => test.a[k] == null).length;
      t = L('Submit the test?', 'टेस्ट जमा करें?');
      h = `<p>${n ? L(`${n} ${n > 1 ? 'questions are' : 'question is'} not answered.`, `${n} प्रश्न बाकी हैं।`) : L('You have answered every question.', 'आपने सभी प्रश्न कर लिए हैं।')} ${L('You cannot change your answers after this.', 'इसके बाद उत्तर बदले नहीं जा सकते।')}</p>${B('submit', '', L('Yes, submit', 'हाँ, जमा करें'), 'big')}${B('sheet', '', L('Go back to the test', 'टेस्ट पर वापस जाएँ'), 'big g')}`;
    } else if (s === 'list') { t = L('All questions', 'सभी प्रश्न'); h = `<div class="pal">${palette()}</div>`; }
    else if (s === 'search') {
      t = L('Search', 'खोजें');
      h = `<input class="sin" id="find" type="search" autocomplete="off" placeholder="${L('Piaget, fractions, water', 'पियाजे, भिन्न, जल')}" aria-label="${L('Search questions and topics', 'प्रश्न और टॉपिक खोजें')}" value="${esc(S.q)}"><div class="rows" id="found">${found()}</div>`;
    } else {
      const d = s.slice(3);
      t = L(`Paper ${P.p}, ${day(d)}`, `पेपर ${P.p}, ${day(d)}`) + shiftOf(P.p, d);
      const go = testOf(P.p, d);
      if (P.p === '2' && !P.st) h = `<p><b>${L('Your subject in Paper 2', 'पेपर 2 में आपका विषय')}</b></p>` + stream();
      else h = `<p class="mu sm">${missing(P.p, d)}</p><h3>${L('Choose a section', 'भाग चुनें')}</h3><div class="rows">${parts(P.p, d).map(k => { const l = inPart(P.p, d, k), n = l.filter(q => att[q.k] != null).length; return row(`paper/${P.p}/${d}/${k}`, subName(k), n ? L(`${n} of ${l.length} done`, `${l.length} में से ${n} हुए`) : `${l.length} ${L('questions', 'प्रश्न')}`); }).join('')}</div>`
        + A(`paper/${P.p}/${d}`, `${L('Practise the full paper', 'पूरे पेपर का अभ्यास')}<small>${L('See each answer as you go', 'हर उत्तर साथ-साथ देखें')}</small>`, 'big') + A(`test/${P.p}/${d}`, `${go ? L('Continue your test', 'अपना टेस्ट जारी रखें') : L('Timed test', 'समय के साथ टेस्ट')}<small>${go ? L(`${clock(go)} left`, `${clock(go)} बाकी`) : L('2 hours 30 minutes, answers at the end', '2 घंटे 30 मिनट, उत्तर अंत में')}</small>`, 'big g')
        + `<a class="big g" href="${BASE}ctet/${d}-paper-${P.p}/pdf/">${L('PDF with answer key', 'उत्तर कुंजी के साथ PDF')}<small>${L('To print or keep', 'छापने या रखने के लिए')}</small></a>`;
    }
    return `<div class="veil" data-a="sheet" data-v=""><div class="sh" data-a="" role="dialog" aria-modal="true" aria-label="${esc(t)}"><header><h2>${esc(t)}</h2>${B('sheet', '', ic('x'), '', `aria-label="${L('Close', 'बंद करें')}"`)}</header>${h}</div></div>`;
  }
  let SI = null, SP = null, SE = 0;                // search index of every question, loaded when search is first opened
  const plain = t => t.toLowerCase().replace(/[’']/g, '').replace(/[^a-z0-9\u0900-\u097f₹%]+/g, ' ').trim();
  const getSearch = () => SP = SP || fetch(BASE + 'assets/search.json?v=' + VER).then(r => { if (!r.ok) throw 0; return r.json(); }).then(d => {
    SI = d.filter(e => e[0] === 'q').map(e => ({ k: e[3].slice(7, -1), t: e[2], h: e[4], s: ' ' + plain(e[2] + ' ' + (e[4] || '')) })); SE = 0; refind();
  }).catch(() => { SP = null; SE = 1; refind(); });
  const refind = () => { const f = document.getElementById('found'); if (f) f.innerHTML = found(); };
  function found() {
    const w = plain(S.q).split(' ').filter(x => x.length > 1);
    if (!w.length) return `<p class="mu">${L('Type a word from a question or topic.', 'प्रश्न या टॉपिक का कोई शब्द लिखें।')}</p>`;
    const all = s => w.every(x => s.includes(x));
    const t = topics().filter(r => all(plain(r.en + ' ' + r.name))).slice(0, 4).map(r => row(`topic/${P.p}/${r.s}/${r.t}`, esc(r.name), L('Topic', 'टॉपिक'))).join('');
    if (!SI && SE) return t + `<p>${L('The questions did not load. Check your internet connection.', 'प्रश्न लोड नहीं हुए। अपना इंटरनेट जाँचें।')}</p>${B('refind', '', L('Try again', 'फिर कोशिश करें'), 'big g')}`;
    if (!SI) return t + `<p class="mu">${L('Searching the questions…', 'प्रश्नों में खोज रहे हैं…')}</p>`;
    const ok = subs(), hits = SI.filter(e => w.every(x => e.s.includes(' ' + x) || x.length > 3 && e.s.includes(x))), l = hits.filter(e => Q[e.k] && Q[e.k].p === P.p && ok.includes(Q[e.k].s));
    const all2 = t2 => `<a class="lnk" href="${BASE}search/?q=${encodeURIComponent(S.q)}">${t2}</a>`;
    return t + l.slice(0, 15).map(e => { const z = HI() && e.h || e.t.split(' || ')[0]; return row('one/' + e.k, esc(z.length > 95 ? z.slice(0, 92) + '…' : z), ''); }).join('')
      + (!l.length && hits.length ? `<p>${L('No question in your paper’s subjects has this.', 'आपके पेपर के विषयों में ऐसा कोई प्रश्न नहीं है।')}</p>` : '')
      + (hits.length > l.length ? all2(L('See results from every paper and subject', 'सभी पेपर और विषयों के परिणाम देखें')) : l.length > 15 ? all2(L('See all results', 'सभी परिणाम देखें')) : '')
      || `<p>${L('Nothing matches. Try another word.', 'कुछ नहीं मिला। दूसरा शब्द आज़माएँ।')}</p>`;
  }

  // ---------- drawing ----------
  let opener = null, page = '', shown = null, shownCard = '', MINE, VEIL;
  if (HOME) {
    HOME.dataset.h1 = HOME.querySelector('h1').innerHTML; HOME.dataset.h2 = HOME.querySelector('h2').innerHTML;
    MINE = document.createElement('div'); MINE.id = 'mine'; HOME.after(MINE);
    VEIL = document.createElement('div'); document.body.append(VEIL);
    const lang = document.querySelector('.top .tb[data-l]'), sp = document.createElement('span');
    sp.id = 'pill'; sp.hidden = true; lang.parentNode.insertBefore(sp, lang.previousElementSibling);
  }
  // Practice page. On a wide screen the question, its passage and the list of numbers each scroll on their own; on a phone the page scrolls.
  // The question stays in sight: a short one is pinned at the top, a long one leaves a bar with its first words that leads back to it.
  let settle = {};
  const wide = () => matchMedia('(min-width:1000px)').matches;
  const scroller = () => APP.querySelector(wide() ? '.scr .qz' : '.scr');
  const above = () => { const g = APP.querySelector('.psg'); return g && !wide() ? g.offsetHeight : 0; };
  const pinned = () => above() + (APP.querySelector('.qz h1.pin') || APP.querySelector('.mini span') || { offsetHeight: 0 }).offsetHeight;
  function place() {
    const h = APP.querySelector('.qz h1'), x = scroller(), g = APP.querySelector('.psg'), up = above();
    h.classList.toggle('pin', h.offsetHeight < x.clientHeight * .34 && !(up && g.open));
    h.closest('.pr').style.setProperty('--up', up + 'px');
    peek();
  }
  function peek() {
    const h = APP && APP.querySelector('.qz h1'); if (!h) return;
    const m = APP.querySelector('.mini'), a = h.getBoundingClientRect(), b = scroller().getBoundingClientRect();
    m.classList.toggle('on', !h.classList.contains('pin') && a.bottom < b.top + above() + 30);
  }
  function draw(o = {}) {
    const f = document.activeElement && document.activeElement.dataset && document.activeElement.dataset.a != null ? { a: document.activeElement.dataset.a, v: document.activeElement.dataset.v } : null;
    const osh = document.querySelector('.sh'), sy = osh ? osh.scrollTop : 0;
    if (HOME) {
      const first = !P.p;
      if (first || X[P.p]) MINE.innerHTML = '';
      const ob = HOME.querySelector('.try .body'), cardAt = [shownCard, ob ? ob.scrollTop : 0];
      HOME.innerHTML = home(); shownCard = sample && sample.k;
      const pl = document.getElementById('pill'); pl.innerHTML = P.p ? papers('inhead') : ''; pl.hidden = !P.p;
      document.documentElement.classList.toggle('has', !first);
      if (first || X[P.p] || S.err) document.documentElement.classList.remove('ret');
      const rv = P.p && X[P.p] ? badge('revise') : '';
      document.querySelectorAll('.top nav a:last-child,.tabs a:last-child').forEach(a => { const d = a.querySelector('.dot'); if (d) d.remove(); a.insertAdjacentHTML('beforeend', rv); });
      VEIL.innerHTML = sheet();
      const w = o.why && HOME.querySelector('.why');       // the card keeps its height; bring the answer into view inside it
      if (w) { const b = w.closest('.body'); b.scrollTop = Math.min(w.offsetTop + w.offsetHeight - b.clientHeight, w.offsetTop - b.querySelector('h2').offsetHeight - 10); } else if (cardAt[0] === (sample && sample.k)) { const b = HOME.querySelector('.try .body'); if (b) b.scrollTop = cardAt[1]; }
    } else {
      const was = ['.scr', '.qz', '.side', '.psg div', '.psg'].map(x => { const e = APP.querySelector(x); return e ? e.scrollTop : 0; }), wasP = (APP.querySelector('.psg') || { dataset: {} }).dataset.c;
      const k = S.v + (S.v === 'practice' && S.set ? S.set.kind + S.set.id + S.i + !!S.set.end : S.v === 'topics' ? S.ts : P.p);
      document.documentElement.lang = P.hi ? 'hi' : 'en';
      APP.innerHTML = (!P.p ? `${head()}<div class="scr"><div class="hero"><div class="wrap narrow"><h1>${L('Which paper are you preparing for?', 'आप किस पेपर की तैयारी कर रहे हैं?')}</h1>${choose()}</div></div></div>`
        : !X[P.p] || S.v === 'practice' && !S.set ? frame(wait()) : V[S.v]()) + sheet();
      const n = APP.querySelector('.scr'), cs = APP.querySelector('.secs [aria-current]');
      if (cs) { const b = cs.closest('.wrap'); b.scrollLeft = cs.offsetLeft - (b.clientWidth - cs.offsetWidth) / 2; }
      const qz = n.querySelector('.qz'), side = n.querySelector('.side'), pg = n.querySelector('.psg');
      if (k === page) { n.scrollTop = was[0]; if (qz) qz.scrollTop = was[1]; }
      if (pg && pg.dataset.c === wasP) { pg.querySelector('div').scrollTop = was[3]; pg.scrollTop = was[4]; }   // stay at the same line of the passage
      if (side) {                          // the list of numbers scrolls on its own and keeps the open question in sight
        side.scrollTop = was[2];
        const c = side.querySelector('.cu'), a = side.getBoundingClientRect(), b = c && c.getBoundingClientRect();
        if (b && b.height && (b.top < a.top + 8 || b.bottom > a.bottom - 8)) side.scrollTop += b.top - a.top - a.height / 2;
      }
      if (qz) place();
      else if (page && S.v === 'practice' && !S.sheet) { const h = APP.querySelector('.scr h1'); if (h) h.focus({ preventScroll: true }); }
      if (k !== page) document.title = (S.v === 'practice' && S.set && X[P.p] ? title(S.set) : S.v === 'practice' || !P.p ? L('Practise CTET questions', 'CTET प्रश्न अभ्यास') : nav().find(x => x[0] === S.v)[1]) + ' | PYQ Karo';
      page = k;
      if (o.why) settle = { k, t: Date.now() + 900 };
      if (qz && settle.k === k && Date.now() < settle.t) {   // also when the votes arrive and redraw the page during the move
        const w = qz.querySelector('.why'), x = scroller();
        if (w) {
          const a = w.getBoundingClientRect(), b = x.getBoundingClientRect(), need = a.bottom - b.bottom + 14, room = a.top - b.top - pinned() - 12;
          if (need > 0) x.scrollBy({ top: Math.min(need, room), behavior: o.why && !matchMedia('(prefers-reduced-motion:reduce)').matches ? 'smooth' : 'auto' });
        }
      }
    }
    const sh = document.querySelector('.sh');
    if (sh && S.sheet === shown) sh.scrollTop = sy;
    else if (sh && S.sheet === 'list') { const c = sh.querySelector('.cu'); if (c) c.scrollIntoView({ block: 'center' }); }
    if (S.sheet && !shown) opener = f;
    if (S.sheet && S.sheet !== shown) (sh.querySelector('#find') || sh.querySelector('header button')).focus({ preventScroll: true });
    else {
      const find = x => x && [...document.querySelectorAll('[data-a]')].find(e => e.dataset.a === x.a && e.dataset.v === x.v && e.offsetWidth);
      // after an answer the options are no longer buttons: go on to Next. After a sheet closes: back to the button that opened it.
      const e = find(f) || shown && !S.sheet && find(opener) || f && f.a === 'pick' && document.querySelector(HOME ? '.try [data-a=more]' : '.pf .big');
      if (e) e.focus({ preventScroll: true });
    }
    shown = S.sheet;
  }
  function need() {                        // load the index, then the open question and the next one
    S.err = 0;
    if (!P.p) return draw();
    const fail = () => { S.err = 1; draw(); };
    const other = HOME ? [(lastTest() || {}).p, P.last && P.last.p].filter(p => p && p !== P.p) : [];
    if (HOME) return Promise.all([index(P.p), ...other.map(p => index(p).catch(() => { }))]).then(() => draw()).catch(fail);
    index(P.p).then(() => {
      if (route.todo) { const t = route.todo; route.todo = null; open(...t); }
      const s = S.v === 'practice' && S.set, k = s && !s.end && s.ks[S.i];
      draw();
      if (!k) return;
      if (!Q[k].o) text(k).then(() => draw()).catch(fail);
      if (s.ks[S.i + 1]) text(s.ks[S.i + 1]).catch(() => { });
    }).catch(fail);
  }

  // ---------- actions ----------
  const redraw = () => { keep(); if (P.p && !X[P.p]) need(); else draw(); };
  const act = {
    lang(v) {
      P.hi = v === '' ? !HI() : v === '1'; redraw();
    },
    fs(v) { P.fs = +v; redraw(); }, ask(v) { S.ask = +v; draw(); }, ts(v) { S.ts = v; draw(); }, yr(v) { S.yr = v; draw(); }, retry() { need(); }, refind() { SE = 0; getSearch(); refind(); document.getElementById('find').focus(); },
    more() {
      const show = () => { draw(); const h = HOME.querySelector('.try h2'); h.focus({ preventScroll: true }); };
      another().then(show).catch(() => { });
    },
    sheet(v) {
      if (v === 'search') getSearch();
      S.sheet = v || null;
      if (!v && route.held) { route.held = false; history.replaceState(null, '', '#papers'); }   // closed without choosing a subject: forget the paper that asked for it
      draw();
    },
    paper(v) {
      const first = !P.p; P.p = v;
      if (first) { S.sheet = v === '2' ? 'paper' : null; scrollTo(0, 0); }
      if (APP && S.v === 'practice') S.v = 'topics';
      redraw();
    },
    stream(v) {
      P.st = v; keep();
      if (route.held) { S.sheet = null; route(); } else redraw();
    },
    pick(v) {
      const i = v.lastIndexOf(':'), k = v.slice(0, i), c = v.slice(i + 1), t = T();
      if (t) { if (!keepTest(k, c)) return gone(); return draw(); }
      if (given(k) != null || S.set && S.set.kind === 'answers') return;
      if (S.set && S.set.re) S.set.re[k] = c;
      answer(k, c); remember(); draw({ why: 1 });
    },
    up() { scroller().scrollTo({ top: 0, behavior: 'smooth' }); },
    step(v) { go(S.i + +v); }, jump(v) { S.sheet = null; go(+v); },
    star(k) {
      const had = bm[k]; bm = load('pk_bm', {});
      const q = Q[k], hi = HI() && q.hq;
      if (had) delete bm[k];
      else bm[k] = { t: (hi || q.q).replace(/\s+/g, ' ').slice(0, 110), u: `${BASE}${hi ? 'hi/q/' : 'ctet/q/'}${k}/`, s: `CTET ${day(q.d)} · ${L('Paper', 'पेपर')} ${q.p} Q${q.n}` };
      save('pk_bm', bm); draw();
    },
    finish() { if (T()) { S.sheet = 'submit'; draw(); } else act.submit(); },
    submit() {
      const s = S.set, t = T(); S.sheet = null;
      if (t && !keepTest()) return gone();
      s.end = 1;
      if (t) {
        s.res = t.a; att = load('pk_att', {}); Object.assign(att, t.a); save('pk_att', att);
        P.res = { p: t.p, d: t.d, st: t.st, a: t.a }; keep();
        tests = loadTests(); delete tests[keyOf(t.p, t.d, t.st)]; save('pk_tests', tests); test = null; history.replaceState(null, '', '#papers');
      } else if (s.kind !== 'answers' && P.last && count(s) === s.ks.length) { delete P.last; keep(); }
      draw();
    },
    unanswered() { S.set.end = 0; go(S.set.ks.findIndex(k => given(k) == null)); },
    leave() { if (T()) { S.sheet = 'list'; draw(); } else act.away(); },
    away() { const f = from() || 'home'; if (T()) keepTest(); location.href = f.includes('/') ? f : link(f); },
    reset() {
      const voted = load('pk_voted', {}); att = load('pk_att', {});
      for (const k in att) if (!k.includes('|')) voted[k] = 1;       // this browser has voted on these; never count it twice
      save('pk_voted', voted);
      Object.keys(localStorage).forEach(k => { if (['pk_att', 'pk_bm', 'pk_last', 'pk_test', 'pk_tests'].includes(k) || k.startsWith('pk_set_')) drop(k); });
      save('pk_reset', Date.now()); att = {}; bm = {}; tests = {}; test = null; delete P.last; delete P.res; S.ask = 0; keep(); draw();
    }
  };
  function answer(k, c) {
    att = load('pk_att', {});              // another tab may have added answers
    const first = !att[k] && !load('pk_voted', {})[k];
    att[k] = c; save('pk_att', att);
    if (first) vote(k, c); else stats(k);
  }
  function go(i) {
    const from = Q[S.set.ks[S.i]];         // on a phone the passage folds after its first question, so the next one is in sight; one tap opens it
    if (from && from.cx && !wide() && S.chose !== from.cid) S.psg = from.cid;
    S.i = Math.max(0, Math.min(S.set.ks.length - 1, i)); if (T()) { test.i = S.i; if (!keepTest()) return gone(); } remember(); need();
  }

  document.addEventListener('click', e => {
    const l = e.target.closest('a[data-l]');
    if (l) { P.hi = l.dataset.l === '1'; keep(); return; }
    const t = e.target.closest('[data-a]');
    const same = APP && e.target.closest('a[href]');
    if (t && act[t.dataset.a]) { e.preventDefault(); act[t.dataset.a](t.dataset.v); }
    else if (same && same.href === location.href && !(e.metaKey || e.ctrlKey || e.shiftKey)) { e.preventDefault(); route(); }   // e.g. Papers on a test result: the browser sees no change of address
    else if (e.target.closest('.sh a')) { S.sheet = null; if (APP) draw(); }
  });
  ROOT.addEventListener('toggle', e => { if (e.target.matches('.psg')) { S.psg = e.target.open ? '' : e.target.dataset.c; place(); } }, true);
  if (APP) {
    APP.addEventListener('click', e => { const g = e.target.closest('.psg summary'); if (g) S.chose = g.parentNode.dataset.c; });
    APP.addEventListener('scroll', e => { if (e.target.matches('.scr,.qz')) peek(); }, true);
    addEventListener('resize', () => { if (APP.querySelector('.qz')) place(); });
  }
  document.addEventListener('input', e => { if (e.target.id === 'find') { S.q = e.target.value; if (!SI) getSearch(); refind(); } });
  document.addEventListener('keydown', e => {
    if (e.key === 'Escape' && S.sheet) return act.sheet('');
    if (S.sheet && e.key === 'Tab') {
      const box = document.querySelector('.sh'), l = [...box.querySelectorAll('button,a,input')], a = document.activeElement, z = e.shiftKey ? l[0] : l[l.length - 1];
      if (a === z || !box.contains(a)) { e.preventDefault(); (e.shiftKey ? l[l.length - 1] : l[0]).focus(); }
      return;
    }
    if (!APP || S.v !== 'practice' || S.sheet || !S.set || S.set.end || !S.set.ks.length || e.metaKey || e.ctrlKey || e.altKey) return;
    const q = Q[S.set.ks[S.i]];
    if ('1234'.includes(e.key) && q.o) act.pick(q.k + ':' + e.key);
    else if (e.key === 'ArrowRight' && S.i < S.set.ks.length - 1) go(S.i + 1);
    else if (e.key === 'ArrowLeft' && S.i) go(S.i - 1);
  });

  // ---------- timed test clock: runs while the test is open, pauses when you leave the page ----------
  function tick() {
    const t = T(), now = Date.now(), d = Math.round((now - (tick.at || now)) / 1000);
    if (!t) { tick.at = now; return; }
    if (d < 1) return;
    tick.at = now; t.left = Math.max(0, t.left - d);
    if (t.left <= 0) return act.submit();
    if ((t.left % 5 === 0 || d > 3) && !keepTest()) return gone();
    const c = APP.querySelector('.clock'); if (c) c.textContent = clock(t);
  }

  if (APP && 'serviceWorker' in navigator && location.protocol === 'https:') addEventListener('load', () => navigator.serviceWorker.register(BASE + 'sw.js').catch(() => { }));

  // ---------- addresses ----------
  function route() {
    let at = location.hash.slice(1); try { at = decodeURIComponent(at); } catch { }   // a damaged address opens Topics
    const [kind, p, ...r] = at.split('/');
    if (T()) keepTest(); else tests = loadTests();
    S.sheet = null; S.ask = 0; S.set = null; route.todo = null; route.held = false;
    if (['topics', 'papers', 'revise'].includes(kind)) { S.v = kind; from(kind); return need(); }
    const m = kind === 'one' && /^ctet-[\d-]+-paper-([12])(-sst)?-q\d+$/.exec(p || '');
    const paper = m ? m[1] : p;
    if (!/^[12]$/.test(paper || '') || !['sub', 'topic', 'paper', 'test', 'answers', 'mix', 'wrong', 'saved', 'one'].includes(kind) || ['sub', 'topic'].includes(kind) && !subsOf(p, 'ms').concat('sst').includes(r[0])) { S.v = 'topics'; return need(); }
    const opt = r[r.length - 1] === 'new' ? r.pop() : '';
    // the address decides the paper, and the stream when it names a subject of the other one
    P.p = paper;
    const sub = m ? (m[2] ? 'sst' : '') : ['sub', 'topic'].includes(kind) ? r[0] : kind === 'paper' ? r[1] : '';
    if (kind === 'test' && paper === '2' && ['ms', 'ss'].includes(r[1])) P.st = r.pop();   // the Continue button names the subject of the test
    if (sub === 'sst') P.st = 'ss'; else if (paper === '2' && (sub === 'maths' || sub === 'science')) P.st = 'ms';
    keep();
    if (paper === '2' && !P.st && ['paper', 'test', 'answers', 'mix'].includes(kind) && !sub) {   // which half of Paper 2? Ask first, then go on.
      S.v = 'papers'; S.sheet = 'paper'; route.held = true;
      return need();
    }
    S.v = 'practice'; page = '';
    route.todo = [kind, paper, m ? p : r.join('/'), opt];
    need();
  }
  function fresh() {                       // brought back by the Back button, or changed in another tab
    att = load('pk_att', {}); bm = load('pk_bm', {}); const p = load('pk_app', {});
    if (!APP) P = p;
    tick.at = Date.now();                  // the time away from the page is not taken from the test
    if (T() && !keepTest()) return gone();
    tests = loadTests(); need();
  }
  addEventListener('pageshow', e => { if (e.persisted) fresh(); });
  addEventListener('storage', e => { if (e.key === 'pk_reset') location.reload(); });
  if (APP) {
    addEventListener('hashchange', route);
    addEventListener('pagehide', () => { if (T()) keepTest(); tick.at = 0; });
    setInterval(tick, 1000);
    const ref = document.referrer;         // where the Back arrow of a set leads: the page of this site you came from
    const nav1 = performance.getEntriesByType && performance.getEntriesByType('navigation')[0], again = nav1 && nav1.type === 'reload';   // a reload does not change where you came from
    if (!again && ref.startsWith(location.origin + BASE) && !ref.startsWith(location.origin + BASE + 'practice/')) {
      const path = ref.slice(location.origin.length).split('#')[0];
      from(path === BASE || path === BASE + 'hi/' ? 'home' : path);
    }
    route();
  } else {
    const c = document.documentElement.classList;
    need();
    if (!P.p && TRIES && P.ti == null) { P.ti = Math.floor(Math.random() * TRIES); keep(); }   // first visit: the question that is already in the page
    else if (!P.p && TRIES) another(() => c.contains('newq')).then(() => { if (c.contains('newq')) draw(); }).catch(() => { }).then(() => c.remove('newq'));
  }
})();
