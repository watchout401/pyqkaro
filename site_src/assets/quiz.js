/* PYQ Karo: instant answer check, saved progress, bookmarks, resume, palette, search filter.
   Everything is stored in this browser's localStorage. No accounts, no tracking. */
(function () {
  function load(k, d) { try { return JSON.parse(localStorage.getItem(k)) || d; } catch (e) { return d; } }
  function save(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch (e) {} }
  var att = load('pk_att', {});   // question id -> chosen option
  var bm = load('pk_bm', {});     // question id -> {t, u, s}
  var layout = document.querySelector('.quizlayout');

  function mark(q, chosen, silent) {
    var ans = q.getAttribute('data-ans').split(',');
    var ok = ans.indexOf(String(chosen)) > -1;
    q.classList.add('done');
    q.querySelectorAll('.opt').forEach(function (o) {
      var n = o.getAttribute('data-n');
      if (ans.indexOf(n) > -1) o.classList.add('right');
      else if (n === String(chosen)) o.classList.add('wrong');
    });
    var res = q.querySelector('.result');
    res.hidden = false; res.className = 'result ' + (ok ? 'r' : 'w');
    res.textContent = ok ? 'Correct!' : 'Not quite. The correct answer is option ' + ans.join(' or ') + '.';
    q.querySelector('.reveal').hidden = true;
    var p = document.querySelector('.pgrid a[data-p="' + q.getAttribute('data-n') + '"]');
    if (p) p.className = ok ? 'r' : 'w';
    return ok;
  }

  function score() {
    if (!layout) return;
    var set = layout.getAttribute('data-set');
    var s = load('pk_set_' + set, {}), r = 0, t = 0;
    for (var k in s) { t++; if (s[k]) r++; }
    document.querySelectorAll('.setscore').forEach(function (e) { e.textContent = 'Score: ' + r + ' / ' + t + ' attempted'; });
  }

  function remember(q) {
    if (!layout) return;
    save('pk_last', { u: location.pathname + '#q' + q.getAttribute('data-n'), t: layout.getAttribute('data-title'),
      n: q.getAttribute('data-n'), total: layout.getAttribute('data-total') });
  }

  document.querySelectorAll('.q').forEach(function (q) {
    var id = q.getAttribute('data-id');
    if (att[id]) mark(q, att[id], true);
    q.querySelectorAll('.opt').forEach(function (b) {
      b.addEventListener('click', function () {
        if (q.classList.contains('done')) return;
        var n = b.getAttribute('data-n');
        var ok = mark(q, n);
        att[id] = n; save('pk_att', att);
        if (layout) {
          var key = 'pk_set_' + layout.getAttribute('data-set'), s = load(key, {});
          s[id] = ok ? 1 : 0; save(key, s); score();
        }
        remember(q);
      });
    });
    q.querySelector('.reveal').addEventListener('click', function (e) {
      q.querySelector('.answer').hidden = false; e.target.hidden = true; remember(q);
    });
    var star = q.querySelector('.star');
    function paint() {
      var on = !!bm[id]; star.textContent = on ? '★' : '☆'; star.classList.toggle('on', on);
      var p = document.querySelector('.pgrid a[data-p="' + q.getAttribute('data-n') + '"]');
      if (p) p.classList.toggle('b', on);
    }
    paint();
    star.addEventListener('click', function () {
      if (bm[id]) delete bm[id];
      else bm[id] = { t: q.getAttribute('data-t'), u: q.getAttribute('data-url'), s: q.getAttribute('data-src') };
      save('pk_bm', bm); paint();
    });
  });
  score();

  // remember the page even before the first answer
  if (layout) {
    var firstQ = document.querySelector('.q');
    var last = load('pk_last', null);
    if (firstQ && (!last || last.u.split('#')[0] !== location.pathname)) remember(firstQ);
    var jump = document.querySelector('.jump');
    if (jump) jump.addEventListener('submit', function (e) {
      e.preventDefault();
      var n = parseInt(jump.querySelector('input').value, 10), per = 25;
      var total = parseInt(layout.getAttribute('data-total'), 10);
      if (!n || n < 1 || n > total) return;
      var page = Math.ceil(n / per), cur = parseInt(layout.getAttribute('data-page'), 10);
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
    r.querySelector('span').textContent = l.t + ' · you stopped at question ' + l.n + ' of ' + l.total;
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
    var ids = Object.keys(bm);
    if (ids.length) {
      list.innerHTML = '';
      ids.forEach(function (id) {
        var b = bm[id], a = document.createElement('a');
        a.className = 'bm'; a.href = b.u;
        var s = document.createElement('small'); s.textContent = b.s;
        var t = document.createElement('span'); t.textContent = b.t;
        a.appendChild(s); a.appendChild(t); list.appendChild(a);
      });
    }
  }

  // dropdown menus (tap to open on phones)
  document.querySelectorAll('.ddb').forEach(function (b) {
    b.addEventListener('click', function (e) {
      e.stopPropagation();
      var d = b.parentNode, open = d.classList.contains('open');
      document.querySelectorAll('.dd.open').forEach(function (x) { x.classList.remove('open'); });
      if (!open) d.classList.add('open');
    });
  });
  document.addEventListener('click', function () {
    document.querySelectorAll('.dd.open').forEach(function (x) { x.classList.remove('open'); });
  });
})();
