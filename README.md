# PYQ Karo

Free practice site for previous-year exam questions, starting with CTET.
Every answer comes from CBSE's final answer key and is checked by an independent solve.

- `data/` – questions with official answers, flags and verification status (one JSON per exam date)
- `tools/extract.py` – pulls English questions out of a CTET booklet (`pdftotext -layout` output)
- `tools/keys.py` – parses the official final answer key PDF text
- `tools/merge.py` – joins questions with keys, cleans maths/chemistry symbols, flags anything doubtful
- `tools/build.py` – builds the static site into `docs/` (served by GitHub Pages)
- `site_src/assets/` – CSS, JS and icon

Build: `python3 tools/build.py` (add `--index` at launch to drop the noindex tag and robots block).

Status values: `verified` (key and independent solve agree), `official-key-only` (published with the CBSE answer, human review pending), `flagged` (not published: figure, table or maths layout needs manual fixing).
