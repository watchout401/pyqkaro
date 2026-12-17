(function () {
  var right = 0, tried = 0;
  var score = document.getElementById('score');
  function upd() { if (score) score.innerHTML = 'Score: <b>' + right + '</b> / ' + tried + ' attempted'; }
  document.querySelectorAll('.q').forEach(function (q) {
    var ans = q.getAttribute('data-ans').split(',');
    var res = q.querySelector('.result'), done = false;
    q.querySelectorAll('.opt').forEach(function (b) {
      b.addEventListener('click', function () {
        if (done) return; done = true; tried++;
        var ok = ans.indexOf(b.getAttribute('data-n')) > -1;
        if (ok) right++;
        b.classList.add(ok ? 'right' : 'wrong');
        q.querySelectorAll('.opt').forEach(function (o) { if (ans.indexOf(o.getAttribute('data-n')) > -1) o.classList.add('right'); });
        res.hidden = false; res.className = 'result ' + (ok ? 'r' : 'w');
        res.textContent = ok ? 'Correct!' : 'Not quite. The correct answer is option ' + ans.join(' or ') + '.';
        q.querySelector('.reveal').hidden = true;
        upd();
      });
    });
    q.querySelector('.reveal').addEventListener('click', function (e) {
      q.querySelector('.answer').hidden = false; e.target.hidden = true;
    });
  });
  var tabs = document.querySelectorAll('.tab');
  tabs.forEach(function (t) {
    t.addEventListener('click', function () {
      tabs.forEach(function (x) { x.classList.remove('active'); });
      t.classList.add('active');
      var s = t.getAttribute('data-sec');
      document.querySelectorAll('#quiz > [data-sec]').forEach(function (el) {
        el.style.display = (s === 'all' || el.getAttribute('data-sec') === s) ? '' : 'none';
      });
      window.scrollTo({ top: 0 });
    });
  });
})();
