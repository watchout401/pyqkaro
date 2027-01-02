/* PYQ Karo: instant answer check, saved progress, bookmarks, resume, palette, search filter.
   Everything is stored in this browser's localStorage. No accounts, no tracking. */
(function () {
  function load(k, d) { try { return JSON.parse(localStorage.getItem(k)) || d; } catch (e) { return d; } }
  function save(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch (e) {} }
  var att = load('pk_att', {});   // question id -> chosen option
  var bm = load('pk_bm', {});     // question id -> {t, u, s}
  var voted = load('pk_voted', {}); // question id -> 1, votes sent before a "clear everything"
  var stamp = load('pk_reset', 0); // time of the last reset, so other open pages know they are out of date
  var layout = document.querySelector('.quizlayout');
  var HI = document.documentElement.lang === 'hi';
  // Answer stats server (Cloudflare Worker). Empty = feature off. Page works the same if it is down.
  var STATS = 'https://pyqkaro-stats.pyqkaro.workers.dev', MIN_VOTES = 20;

  // ---------- reset saved answers ----------
  // Resets never forget which questions this browser has voted on, so nobody is counted twice in the percentages.
  var setReset = null;
  // Link-style button that asks once more before it runs go(). No browser pop-up.
  function resetBtn(label, ask, go) {
    var w = document.createElement('span'), b = document.createElement('button');
    w.className = 'reset'; b.type = 'button'; b.textContent = label; w.appendChild(b);
    b.addEventListener('click', function () {
      var c = document.createElement('span'), t = document.createElement('span');
      var y = document.createElement('button'), n = document.createElement('button');
      c.setAttribute('role', 'group'); t.textContent = ask + ' ';
      y.type = n.type = 'button'; y.className = 'yes';
      y.textContent = HI ? 'हाँ, हटाएँ' : 'Yes, clear'; n.textContent = HI ? 'रद्द करें' : 'Cancel';
      y.addEventListener('click', function () { go(); save('pk_reset', Date.now()); location.reload(); });
      n.addEventListener('click', function () { w.removeChild(c); b.hidden = false; b.focus(); });
      c.appendChild(t); c.appendChild(y); c.appendChild(n);
      b.hidden = true; w.appendChild(c); n.focus();
    });
    return w;
  }
  function drop(k) { try { localStorage.removeItem(k); } catch (e) {} }
  // Take the answers given in one place (a set with all its pages, or a single question page) out of the whole site:
  // Home, Revise, the practice page and the scores of other sets.
  function clearPlace(place) {
    att = load('pk_att', {}); voted = load('pk_voted', {});
    var ids = load('pk_set_' + place, {});
    for (var k in att) if (k.indexOf(place + '|') === 0) ids[k.slice(place.length + 1)] = 1;
    for (k in att) if (ids.hasOwnProperty(k.slice(k.indexOf('|') + 1))) { if (k.indexOf('|') < 0) voted[k] = 1; delete att[k]; }
    save('pk_att', att); save('pk_voted', voted); drop('pk_set_' + place);
    try {
      Object.keys(localStorage).forEach(function (n) {
        if (n.indexOf('pk_set_') !== 0) return;
        var s = load(n, {}), hit = false;
        for (var id in s) if (ids.hasOwnProperty(id)) { delete s[id]; hit = true; }
        if (hit) save(n, s);
      });
    } catch (e) {}
    var p = load('pk_app', {});
    if (p.last) delete p.last.c;  // how many are done there: counted again when that set is opened
    [p.last && p.last.re, p.res && p.res.a].forEach(function (o) { for (var id in o) if (ids.hasOwnProperty(id)) delete o[id]; });
    save('pk_app', p);
  }
  function clearAll() {
    att = load('pk_att', {}); voted = load('pk_voted', {});
    for (var k in att) if (k.indexOf('|') < 0) voted[k] = 1;
    save('pk_voted', voted);
    var p = load('pk_app', {}); delete p.last; delete p.res; save('pk_app', p);
    try {
      Object.keys(localStorage).forEach(function (k) {
        if (k === 'pk_att' || k === 'pk_bm' || k === 'pk_last' || k === 'pk_test' || k === 'pk_tests' || k.indexOf('pk_set_') === 0) drop(k);
      });
    } catch (e) {}
  }
  // A page left open in another tab, or brought back by the Back button, still holds the old answers.
  function stale() { if (load('pk_reset', 0) !== stamp) location.reload(); }
  window.addEventListener('storage', function (e) { if (e.key === 'pk_reset') stale(); });
  window.addEventListener('pageshow', function (e) { if (e.persisted) stale(); });

  function mark(q, chosen) {
    var ans = q.getAttribute('data-ans').split(',');
    var ok = ans.indexOf(String(chosen)) > -1;
    q.classList.add('done'); q.setAttribute('data-chosen', chosen);
    q.querySelectorAll('.opt').forEach(function (o) {
      var n = o.getAttribute('data-n');
      if (ans.indexOf(n) > -1) o.classList.add('right');
      else if (n === String(chosen)) o.classList.add('wrong');
    });
    var res = q.querySelector('.result');
    res.hidden = false; res.className = 'result ' + (ok ? 'r' : 'w');
    res.textContent = HI ? (ok ? 'सही उत्तर!' : 'गलत। सही उत्तर विकल्प ' + ans.join(' या ') + ' है।')
      : (ok ? 'Correct!' : 'Not quite. The correct answer is option ' + ans.join(' or ') + '.');
    var a = q.querySelector('.answer'); if (a) a.hidden = false; // show correct answer + explanation after any attempt
    var p = document.querySelector('.pgrid a[data-p="' + q.getAttribute('data-n') + '"]');
    if (p) p.className = ok ? 'r' : 'w';
    return ok;
  }

  function score() {
    if (!layout) return;
    var set = layout.getAttribute('data-set');
    var s = load('pk_set_' + set, {}), r = 0, t = 0;
    for (var k in s) { t++; if (s[k]) r++; }
    document.querySelectorAll('.setscore').forEach(function (e) { e.textContent = HI ? 'स्कोर: ' + r + ' / ' + t + ' हल किए' : 'Score: ' + r + ' / ' + t + ' attempted'; });
    if (setReset) setReset.hidden = !t;
  }

  function remember(q) {
    if (!layout) return;
    save('pk_last', { u: location.pathname + '#q' + q.getAttribute('data-n'), t: layout.getAttribute('data-title'),
      n: q.getAttribute('data-no'), d: Date.now() });
  }

  var singleReset = null, meta = document.querySelector('.quizlayout .setscore'), one = document.querySelector('.single');
  if (meta) {
    setReset = resetBtn(HI ? 'उत्तर रीसेट करें' : 'Reset answers',
      HI ? 'इस सेट के आपके उत्तर और स्कोर पूरी साइट से हटाएँ?' : 'Clear your answers and score for this set, everywhere on the site?',
      function () { clearPlace(layout.getAttribute('data-set')); });
    setReset.hidden = true; meta.parentNode.appendChild(setReset);
  }
  if (one && !layout) {
    singleReset = resetBtn(HI ? 'उत्तर रीसेट करें' : 'Reset answer', HI ? 'इस प्रश्न का आपका उत्तर हटाएँ?' : 'Clear your answer to this question?',
      function () { clearPlace(location.pathname); });
    singleReset.hidden = true; one.appendChild(singleReset);
  }
  var fine = document.querySelector('.foot .fine');
  if (fine) {
    var all = document.createElement('p');
    all.appendChild(resetBtn(HI ? 'मेरा सारा सेव डेटा हटाएँ' : 'Clear all my saved data',
      HI ? 'पूरी साइट के आपके सभी उत्तर, स्कोर, बुकमार्क और रुकने की जगह हटाएँ? यह वापस नहीं आएगा।'
        : 'Clear all your answers, scores, bookmarks and the place you stopped, across the whole site? This cannot be undone.', clearAll));
    fine.parentNode.insertBefore(all, fine);
  }

  document.querySelectorAll('.q').forEach(function (q) {
    var id = q.getAttribute('data-id');
    // Restore an earlier answer only in the place it was given, so one tap never opens answers
    // elsewhere (the same question also sits on subject, paper, single and Hindi pages).
    // att[id] = latest choice anywhere; att[place + '|' + id] = the choice made here.
    var set = layout && layout.getAttribute('data-set'), here = (set || location.pathname) + '|' + id;
    var old = att[here] || (set && load('pk_set_' + set, {}).hasOwnProperty(id) && att[id]);
    if (old) { mark(q, old); if (singleReset) singleReset.hidden = false; }
    q.querySelectorAll('.opt').forEach(function (b) {
      b.addEventListener('click', function () {
        if (q.classList.contains('done')) return;
        var n = b.getAttribute('data-n');
        var ok = mark(q, n);
        att = load('pk_att', {}); voted = load('pk_voted', {});   // read again: another tab may have added answers
        var first = !att[id] && !voted[id];  // count one vote per question, however many pages it is answered on
        att[id] = att[here] = n; save('pk_att', att);
        if (first) vote(q, id, n); else loadStats([q]);
        if (layout) {
          var key = 'pk_set_' + layout.getAttribute('data-set'), s = load(key, {});
          s[id] = ok ? 1 : 0; save(key, s); score();
        }
        if (singleReset) singleReset.hidden = false;
        remember(q);
      });
    });
    var star = q.querySelector('.star');
    function paint() {
      var on = !!bm[id]; star.textContent = on ? '★' : '☆'; star.classList.toggle('on', on);
      var p = document.querySelector('.pgrid a[data-p="' + q.getAttribute('data-n') + '"]');
      if (p) p.classList.toggle('b', on);
    }
    paint();
    star.addEventListener('click', function () {
      var had = !!bm[id]; bm = load('pk_bm', {});   // read again: another tab may have added bookmarks
      if (had) delete bm[id];
      else bm[id] = { t: q.getAttribute('data-t'), u: q.getAttribute('data-url'), s: q.getAttribute('data-src') };
      save('pk_bm', bm); paint();
    });
  });
  score();
  loadStats();

  if (layout) {
    var jump = document.querySelector('.jump');
    if (jump) jump.addEventListener('submit', function (e) {
      e.preventDefault();
      var n = parseInt(jump.querySelector('input').value, 10), per = 25;
      var total = parseInt(layout.getAttribute('data-total'), 10), cur = parseInt(layout.getAttribute('data-page'), 10);
      if (!n || n < 1) return;
      var nos = jump.getAttribute('data-nos');
      if (nos) {
        // full paper: the typed number is the booklet's. Take the closest published one; Paper 2 has
        // Q31-90 in two streams, so on a tie pick the one nearest to the page being read.
        var here = (cur - 0.5) * per, best = 0, bd = 1e9, bp = 1e9;
        nos.split(',').forEach(function (v, i) {
          var d = Math.abs(v - n), pd = Math.abs(i + 1 - here);
          if (d < bd || (d === bd && pd < bp)) { best = i + 1; bd = d; bp = pd; }
        });
        n = best;
      }
      if (n > total) return;
      var page = Math.ceil(n / per);
      if (page === cur) { location.hash = 'q' + n; return; }
      var base = location.pathname.replace(/page-\d+\/(index\.html)?$/, '').replace(/index\.html$/, '');
      location.href = base + (page === 1 ? '' : 'page-' + page + '/') + '#q' + n;
    });
  }

  // "Continue practice" card
  document.querySelectorAll('.resume').forEach(function (r) {
    var l = load('pk_last', null);
    if (!l || (layout && l.u.split('#')[0] === location.pathname)) return;
    r.hidden = false;
    r.querySelector('span').textContent = l.t + (HI ? ' · आप प्रश्न ' + l.n + ' पर रुके थे' : ' · you stopped at question ' + l.n);
    r.querySelector('a').href = l.u;
  });

  // search filter on hub pages
  document.querySelectorAll('.filter').forEach(function (inp) {
    inp.addEventListener('input', function () {
      var v = inp.value.toLowerCase().trim();
      document.querySelectorAll('.scard, .ycard').forEach(function (c) {
        var hay = (c.getAttribute('data-name') || '') + ' ' + c.textContent.toLowerCase();
        c.style.display = !v || v.split(/\s+/).every(function (w) { return hay.indexOf(w) > -1; }) ? '' : 'none';
      });
      document.querySelectorAll('.yh').forEach(function (h) {
        var g = h.nextElementSibling, any = false;
        g.querySelectorAll('.ycard').forEach(function (c) { if (c.style.display !== 'none') any = true; });
        h.style.display = g.style.display = any ? '' : 'none';
      });
    });
  });

  // bookmarks page
  var list = document.getElementById('bmlist');
  if (list) {
    var EMPTY = list.innerHTML, ids = Object.keys(bm);
    if (ids.length) {
      list.innerHTML = '';
      ids.forEach(function (id) {
        var b = bm[id], a = document.createElement('a');
        a.className = 'bm'; a.href = b.u;
        var s = document.createElement('small'); s.textContent = b.s;
        var t = document.createElement('span'); t.textContent = b.t;
        var r = document.createElement('div'), x = document.createElement('button');
        r.className = 'bmr'; x.type = 'button'; x.className = 'bmx'; x.textContent = '×'; x.setAttribute('aria-label', 'Remove this bookmark');
        x.addEventListener('click', function () {
          bm = load('pk_bm', {}); delete bm[id]; save('pk_bm', bm); list.removeChild(r);
          if (!list.children.length) list.innerHTML = EMPTY;
        });
        a.appendChild(s); a.appendChild(t); r.appendChild(a); r.appendChild(x); list.appendChild(r);
      });
    }
  }


  // ---------- "X% of visitors chose this" ----------
  function api(path, opts) {
    if (!STATS || !window.fetch) return Promise.reject();
    var ctl = window.AbortController ? new AbortController() : null;
    if (ctl) setTimeout(function () { ctl.abort(); }, 5000);
    opts = opts || {}; if (ctl) opts.signal = ctl.signal;
    return fetch(STATS + path, opts).then(function (r) { if (!r.ok) throw 0; return r.json(); });
  }
  function fmt(n) { return n.toLocaleString('en-IN'); }
  function showStats(q, c, chosen) {
    if (!c || c.length !== 4) return;
    var total = c[0] + c[1] + c[2] + c[3];
    var box = q.querySelector('.vstat');
    if (!box) {
      box = document.createElement('p'); box.className = 'vstat';
      var res = q.querySelector('.result'); res.parentNode.insertBefore(box, res.nextSibling);
    }
    if (total < MIN_VOTES) {
      box.textContent = HI ? 'अब तक ' + fmt(total) + (total === 1 ? ' व्यक्ति ने' : ' लोगों ने') + ' यह प्रश्न हल किया। ' + MIN_VOTES + ' उत्तर होने पर प्रतिशत दिखेगा।'
        : fmt(total) + (total === 1 ? ' person has' : ' people have') + ' answered this so far. Percentages appear after ' + MIN_VOTES + ' answers.';
      return;
    }
    var ans = q.getAttribute('data-ans').split(','), right = 0;
    function pct(n) { return Math.round(n * 100 / total); }
    q.querySelectorAll('.opt').forEach(function (o) {
      var n = parseInt(o.getAttribute('data-n'), 10), v = c[n - 1] || 0;
      if (ans.indexOf(String(n)) > -1) right += v;
      var t = o.querySelector('.pct');
      if (!t) { t = document.createElement('i'); t.className = 'pct'; o.appendChild(t); }
      t.textContent = pct(v) + '%';
      o.style.setProperty('--p', pct(v) + '%'); o.classList.add('hasp');
    });
    var ok = ans.indexOf(String(chosen)) > -1, mine = pct(c[chosen - 1] || 0), r = pct(right);
    var txt;
    if (HI) txt = ok ? r + '% लोगों ने सही उत्तर चुना।'
      : mine + '% लोगों ने भी यही गलत विकल्प चुना। ' + r + '% ने सही उत्तर चुना।';
    else txt = ok ? r + '% of people chose the correct answer.'
      : mine + '% of people also chose this wrong option. ' + r + '% got it right.';
    box.textContent = txt + (HI ? ' (' + fmt(total) + ' उत्तर)' : ' (' + fmt(total) + ' answers)');
    box.className = 'vstat ' + (ok ? 'r' : 'w');
  }
  function vote(q, id, n) {
    api('/vote', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ id: id, o: parseInt(n, 10) }) })
      .then(function (d) { showStats(q, d.c, parseInt(n, 10)); }).catch(function () {});
  }
  function loadStats(only) {
    var qs = only || [].slice.call(document.querySelectorAll('.q.done'));
    for (var i = 0; i < qs.length; i += 30) (function (part) {
      api('/stats?ids=' + part.map(function (q) { return encodeURIComponent(q.getAttribute('data-id')); }).join(','))
        .then(function (d) {
          part.forEach(function (q) { var id = q.getAttribute('data-id'); showStats(q, d[id], parseInt(q.getAttribute('data-chosen'), 10)); });
        }).catch(function () {});
    })(qs.slice(i, i + 30));
  }

  // ---------- site search (index loaded on first use) ----------
  var BASE = document.body.getAttribute('data-base') || '/';
  var IDX = null, IDXP = null;
  function norm(t) { return (t || '').toLowerCase().replace(/[’']/g, '').replace(/[^a-z0-9\u0900-\u097f₹%]+/g, ' ').trim(); }
  function getIdx() {
    if (!IDXP) IDXP = fetch(BASE + 'assets/search.json?v=' + (document.body.getAttribute('data-v') || '1')).then(function (r) { if (!r.ok) throw 0; return r.json(); }).then(function (d) {
      IDX = d.map(function (e) { return { k: e[0], l: e[1], t: e[2], u: e[3], h: ' ' + norm(e[1] + ' ' + e[2] + ' ' + (e[4] || '')) + ' ' }; });
      return IDX;
    }, function (e) { IDXP = null; throw e; });   // not loaded: the next search tries again
    return IDXP;
  }
  var NOLOAD = '<p class="snone">Search did not load. Check your internet connection and try again.</p>';
  function find(q, max) {
    var nq = norm(q); if (nq.length < 2) return [];
    var toks = nq.split(' '), out = [];
    for (var i = 0; i < IDX.length; i++) {
      var e = IDX[i], ok = true, sc = 0;
      for (var j = 0; j < toks.length; j++) {
        var p = e.h.indexOf(toks[j]);
        if (p < 0) { ok = false; break; }
        if (e.h.indexOf(' ' + toks[j] + ' ') > -1) sc += 2; else if (e.h.indexOf(' ' + toks[j]) > -1) sc += 1;
      }
      if (!ok) continue;
      if (e.k === 'p') sc += 20;
      if (toks.length > 1 && e.h.indexOf(' ' + nq) > -1) sc += 10;
      out.push([sc, i]);
    }
    out.sort(function (a, b) { return b[0] - a[0] || a[1] - b[1]; });
    return { n: out.length, r: out.slice(0, max).map(function (x) { return IDX[x[1]]; }) };
  }
  function esc(t) { var d = document.createElement('div'); d.textContent = t; return d.innerHTML; }
  function hl(t, q) {
    // All words in one pass over the plain text, so a word is never looked for inside the <mark> put around another one.
    var w = norm(q).split(' ').filter(function (w) { return w.length > 1; }).sort(function (a, b) { return b.length - a.length; });
    if (!w.length) return esc(t);
    return t.split(new RegExp('(' + w.join('|') + ')', 'i')).map(function (s, i) { return i % 2 ? '<mark>' + esc(s) + '</mark>' : esc(s); }).join('');
  }
  function item(e, q) {
    var txt = e.k === 'q' ? e.t.split(' || ')[0] : '';
    return '<a class="sr ' + e.k + '" href="' + BASE + e.u + '"><small>' + (e.k === 'p' ? 'Page · ' : '') + esc(e.l) + '</small>' +
      (txt ? '<span>' + hl(txt.length > 180 ? txt.slice(0, 180) + '…' : txt, q) + '</span>' : '') + '</a>';
  }
  document.querySelectorAll('form.search').forEach(function (f) {
    var inp = f.querySelector('input'), box = f.querySelector('.sres'), timer;
    if (document.getElementById('sfull')) return; // full results page handles itself
    function run() {
      var v = inp.value;
      if (norm(v).length < 2) { box.hidden = true; return; }
      getIdx().then(function () {
        var res = find(v, 8);
        box.innerHTML = res.r.length ? res.r.map(function (e) { return item(e, v); }).join('') +
          '<a class="sall" href="' + BASE + 'search/?q=' + encodeURIComponent(v) + '">See all ' + res.n.toLocaleString('en-IN') + ' results →</a>'
          : '<p class="snone">No match. Try another word, e.g. <b>Piaget</b>, <b>fractions</b>, <b>2024</b>.</p>';
        box.hidden = false;
      }).catch(function () { box.innerHTML = NOLOAD; box.hidden = false; });
    }
    inp.addEventListener('focus', function () { getIdx().catch(function () {}); if (inp.value) run(); });
    inp.addEventListener('input', function () { clearTimeout(timer); timer = setTimeout(run, 120); });
    inp.addEventListener('keydown', function (e) { if (e.key === 'Escape') box.hidden = true; });
    document.addEventListener('click', function (e) { if (!f.contains(e.target)) box.hidden = true; });
  });
  var full = document.getElementById('sfull');
  if (full) {
    var sf = document.querySelector('form.search'), si = sf.querySelector('input');
    var q0 = new URLSearchParams(location.search).get('q') || '';
    si.value = q0;
    var intro = full.innerHTML;
    function show(v) {
      if (norm(v).length < 2) { full.innerHTML = intro; return; }
      full.innerHTML = '<p class="muted">Searching…</p>';
      getIdx().then(function () {
        if (si.value !== v) return;          // an older word: its answer came late
        var res = find(v, 100);
        full.innerHTML = '<p class="muted">' + res.n.toLocaleString('en-IN') + ' results for “' + esc(v) + '”' + (res.n > 100 ? ' (showing the top 100)' : '') + '</p>' +
          (res.r.length ? res.r.map(function (e) { return item(e, v); }).join('') : '<p>No match. Try a different word.</p>');
      }).catch(function () { full.innerHTML = NOLOAD; });
    }
    // the word stays in the address, so a reload or a shared link shows the same results
    function go() { history.replaceState(null, '', si.value ? '?q=' + encodeURIComponent(si.value) : location.pathname); show(si.value); }
    sf.addEventListener('submit', function (e) { e.preventDefault(); go(); });
    var t2; si.addEventListener('input', function () { clearTimeout(t2); t2 = setTimeout(go, 250); });
    if (q0) show(q0); else si.focus();
  }

  // ---------- the passage stays one tap away while its questions are read ----------
  // A button appears when a question is on screen and its passage is not; it opens the passage at the bottom, next to the question.
  (function () {
    var groups = [].map.call(document.querySelectorAll('.passage[data-k]'), function (p) {
      var l = [], e = p.nextElementSibling, k = +p.getAttribute('data-k');
      while (e && l.length < k) { if (e.matches('.q,.single')) l.push(e); e = e.nextElementSibling; }
      return { p: p, l: l };
    }).filter(function (g) { return g.l.length; });
    if (!groups.length) return;
    var go = document.createElement('button'), dock = document.createElement('section'), now = null, open = false, wait = 0;
    go.type = 'button'; go.className = 'pgo'; go.hidden = true;
    dock.className = 'pdock'; dock.hidden = true;
    document.body.appendChild(go); document.body.appendChild(dock);
    function look() {
      wait = 0;
      var h = innerHeight, g = groups.filter(function (g) {
        return g.p.getBoundingClientRect().bottom < 110 && g.l[g.l.length - 1].getBoundingClientRect().bottom > 160 && g.l[0].getBoundingClientRect().top < h;
      })[0] || null;
      if (g !== now) {
        now = g;
        if (g) {
          var poem = g.p.querySelector('.poem'), t = HI ? (poem ? 'कविता' : 'गद्यांश') : poem ? 'Poem' : 'Passage';
          go.textContent = HI ? t + ' देखें' : 'Show ' + t.toLowerCase();
          dock.innerHTML = '<header><span>' + t + '</span><button type="button">' + (HI ? 'बंद करें' : 'Close') + '</button></header>';
          dock.setAttribute('aria-label', t);
          dock.appendChild(g.p.querySelector('.ptext').cloneNode(true));
          dock.querySelector('button').addEventListener('click', function () { open = false; look(); if (!go.hidden) go.focus(); });
        }
      }
      go.hidden = !g || open; dock.hidden = !g || !open;
    }
    go.addEventListener('click', function () { open = true; look(); dock.querySelector('button').focus(); });
    addEventListener('scroll', function () { if (!wait) wait = requestAnimationFrame(look); }, { passive: true });
    addEventListener('resize', look);
    look();
  })();

  // Topics and Papers in the menu, and every topic name, are links to list pages; a plain tap opens the same place on the practice page
  document.addEventListener('click', function (e) {
    var a = e.target.closest && e.target.closest('a[data-go]');
    if (!a || e.defaultPrevented || e.button || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;
    e.preventDefault();
    location.href = BASE + 'practice/' + (HI ? '?l=hi' : '') + '#' + a.getAttribute('data-go');
  });

  // pages that were opened stay readable without internet (sw.js)
  if ('serviceWorker' in navigator && location.protocol === 'https:') addEventListener('load', function () { navigator.serviceWorker.register(BASE + 'sw.js').catch(function () {}); });

  // the language link in the header is remembered for the practice page and the home page (assets/app.js)
  document.querySelectorAll('a[data-l]').forEach(function (a) {
    a.addEventListener('click', function () { var p = load('pk_app', {}); p.hi = a.getAttribute('data-l') === '1'; save('pk_app', p); });
  });
})();
