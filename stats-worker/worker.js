// PYQ Karo answer stats: counts how many visitors picked each option of each question.
// Stores only (question id, option number, count). No names, IPs or cookies are saved.
//
// Cloudflare Worker with a D1 database bound as DB. Table: see schema.sql.
//   POST /vote   body {"id": "<question id>", "o": 1-4}  -> {"id": ..., "c": [n1, n2, n3, n4]}
//   GET  /stats?ids=<id>,<id>,...  (max 30)            -> {"<id>": [n1, n2, n3, n4], ...}

const ORIGINS = ['https://pyqkaro.in', 'https://www.pyqkaro.in', 'https://watchout401.github.io'];
const ID_RE = /^[a-z0-9-]{5,80}$/;

function cors(req) {
  const o = req.headers.get('Origin') || '';
  const h = { 'Access-Control-Allow-Methods': 'GET, POST, OPTIONS', 'Access-Control-Allow-Headers': 'Content-Type',
    'Access-Control-Max-Age': '86400', 'Vary': 'Origin' };
  if (ORIGINS.includes(o) || /^http:\/\/(localhost|127\.0\.0\.1)(:\d+)?$/.test(o)) h['Access-Control-Allow-Origin'] = o;
  return h;
}

function json(req, data, status = 200, extra = {}) {
  return new Response(JSON.stringify(data), { status,
    headers: { 'Content-Type': 'application/json', ...cors(req), ...extra } });
}

async function counts(db, ids) {
  const out = {};
  ids.forEach((id) => { out[id] = [0, 0, 0, 0]; });
  if (!ids.length) return out;
  const q = 'SELECT qid, opt, n FROM votes WHERE qid IN (' + ids.map(() => '?').join(',') + ')';
  const { results } = await db.prepare(q).bind(...ids).all();
  for (const r of results) if (out[r.qid] && r.opt >= 1 && r.opt <= 4) out[r.qid][r.opt - 1] = r.n;
  return out;
}

export default {
  async fetch(req, env) {
    const url = new URL(req.url);
    if (req.method === 'OPTIONS') return new Response(null, { status: 204, headers: cors(req) });
    try {
      if (url.pathname === '/vote' && req.method === 'POST') {
        const body = await req.json().catch(() => null);
        const id = body && String(body.id || ''), o = body && Number(body.o);
        if (!ID_RE.test(id) || !(o >= 1 && o <= 4) || !Number.isInteger(o)) return json(req, { error: 'bad input' }, 400);
        await env.DB.prepare('INSERT INTO votes (qid, opt, n) VALUES (?, ?, 1) ON CONFLICT(qid, opt) DO UPDATE SET n = n + 1')
          .bind(id, o).run();
        const c = await counts(env.DB, [id]);
        return json(req, { id, c: c[id] });
      }
      if (url.pathname === '/stats' && req.method === 'GET') {
        const ids = [...new Set((url.searchParams.get('ids') || '').split(',').filter((x) => ID_RE.test(x)))].slice(0, 30);
        return json(req, await counts(env.DB, ids), 200, { 'Cache-Control': 'public, max-age=60' });
      }
      if (url.pathname === '/') return json(req, { ok: true, service: 'pyqkaro-stats' });
      return json(req, { error: 'not found' }, 404);
    } catch (e) {
      return json(req, { error: 'server' }, 500);
    }
  },
};
