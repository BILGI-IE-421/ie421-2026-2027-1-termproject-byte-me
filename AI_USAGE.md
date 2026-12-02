# AI usage statement

List every use of an AI assistant (ChatGPT, Claude, Copilot, Gemini, etc.) in this project. Every member must be able to explain all submitted code and figures.

| Date | Tool | Task (what you asked) | Where it is used (file/section) | What you verified and how |
|---|---|---|---|---|
| 2026-11-18 | Claude | Generated `scripts/figures.py`, the two M2 figures and `index.html`; wrote `scripts/common.py` and added the join step to `scripts/preprocess.py` | M2 versions of `index.html`, `visuals/`, `scripts/` | Opened the live site and checked that both figures render; checked that the numbers in each takeaway (20 → 2 weeks; 3% vs 43%) match the figures; structure-check passed. |
| 2026-11-29 | TEAM: tool used for the M3 draft | TEAM: Meriç to describe the help used for the draft site (mericoncu.github.io/byte-me) | Draft only; replaced by the files below | TEAM: fill in |
| 2026-11-29 | Claude | Reviewed the M3 draft against the course requirements and listed problems and simplifications | Planning only | TEAM: fill in (e.g. checked each point against the requirements page) |
| 2026-11-29 | Claude | Rewrote `scripts/common.py`, `scripts/preprocess.py` and `scripts/figures.py`; produced Figures 1-6 and the tables in `data/`; drafted the text of `index.html`, the README abstract and the data card update | `scripts/`, `visuals/`, `data/`, `index.html`, `README.md`, `data/README.md` | Claude ran the full pipeline from raw data and checked every number on the page against `data/site_numbers.json`. TEAM: each owner re-ran the scripts, read their figure's code line by line, and rewrote the text in their own words (fill in who checked what). |

Sections written in our own words: data card, limitations, conclusions. TEAM: these were drafted with Claude on 2026-11-29; rewrite them in your own words, or declare here which sentences you kept.
