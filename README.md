# IE 421 - Data Science for Engineers Term Project

## Disposable Hits, Global Sounds: Music Under Platform Capitalism

Popular music now circulates on streaming platforms that make almost every song available in almost every country. This project asks whether platform capitalism has made hits disposable and musical taste global. We combine weekly Billboard Hot 100 charts (1958–2021) with daily Spotify Top 50 charts for 72 countries and the Global chart (October 2023–June 2025). Because the two sources do not overlap in time, we join them by song rather than by date. Q1 shows that the median Hot 100 lifespan rose from 7 weeks in the 1960s to 20 weeks in 2001 and fell to 2 weeks for 2020 debuts, but the fall is a split: Top-10 songs of 2015–2020 lasted 28 weeks, while songs peaking at No. 51–100, many of them from album drops, lasted one week. Q2 shows no single global taste: Canada and the UK share 41% of their chart with the Global Top 50, Türkiye and Nigeria 0.4%, and two countries share 6.4% on average. Q3 shows that the 1% of tracks reaching more than 20 countries within two weeks last 40 days, against 6 for local songs. Platform capitalism polarizes rather than flattens.

## Student Names

- Aleyna Cingiler (123203093)
- Meryem Öncü (125203106)
- Hakan Yıldırım (122203040)
- Abdüssamet Tutal (123203085)

## Files (Explain each of them with a sentence)

- `data/README.md`: The data card: sources, licenses, ranges, units, known issues and every cleaning decision.
- `data/*.csv`, `data/site_numbers.json`: Small aggregated tables behind each figure and every number quoted on the site, written by `scripts/figures.py` (raw files stay in `data/raw/`, cleaned tables in `data/processed/`; both are regenerated, not committed).
- `scripts/common.py`: Shared settings used by every script: folder paths, the single date parser, the song key used for the join, and the country codes.
- `scripts/download_data.py`: Downloads both Kaggle datasets into `data/raw/`.
- `scripts/preprocess.py`: Cleans both sources, reshapes them (song-level Billboard table, weekly country charts, track-level Spotify table) and joins them at song level.
- `scripts/eda.ipynb`: Exploratory analysis: first contact, one variable at a time, relationships.
- `scripts/figures.py`: Computes every number on the site, writes the summary tables in `data/` and the static PNG versions of the three Billboard figures.
- `scripts/site_charts.py`: Turns the summary tables in `data/` into the interactive, site-themed charts (`visuals/site_charts.js`); needs no raw data.
- `visuals/`: `site_charts.js` (the six interactive charts on the site: trend, distribution, comparison, choropleth map, scatter plot and the 40+ countries "tree", plus a small monthly line), static PNGs of Figures 1-3, and `topojson/world_110m.json` (country outlines for the map, from plotly.js).
- `index.html`: The project website on GitHub Pages (styles and scripts are inside the file). The spinning record at the top right is the menu: each ring is one section, and the tonearm follows the reading position.
- `assets/fonts/`: The two typefaces used on the site (Archivo and Figtree, SIL Open Font License), self-hosted.
- `PROPOSAL.md`, `AI_USAGE.md`: Our project proposal and our AI usage declaration.
- `requirements.txt`: Python libraries imported by the scripts and the notebook.
- `.github/`: The automatic repository structure and script-compilation check (`structure-check.yml`).

## How to run (from the repository root)

```
pip install -r requirements.txt
python scripts/download_data.py
python scripts/preprocess.py
python scripts/figures.py
python scripts/site_charts.py
```

`preprocess.py` takes about 15 seconds and `figures.py` about 10 seconds on a laptop; `site_charts.py` takes a second and can be run on its own after changing a chart. Open `scripts/eda.ipynb` after `preprocess.py` has run.

## Key findings

- The median Hot 100 lifespan rose from 7 weeks (1960s) to 20 weeks (2001) and fell to 2 weeks (2020 debuts); 43% of 2015–2020 debuts spent two weeks or less on the chart, against 3% in 1990–2004.
- The fall is a split, not a collapse: Top-10 songs lasted longer in 2015–2020 (28 weeks, up from 23), while songs peaking at No. 51–100 fell from 9 weeks to 1; 34% of 2015–2020 debuts came in album drops.
- There is no single global taste: English-speaking markets share about 40% of their chart with the Global Top 50, Türkiye and Nigeria 0.4%; similarity follows language blocs (Honduras–El Salvador 69%, Canada–US 63%).
- Reach is concentrated: 82% of Spotify tracks start in one country (median 6 days on chart); tracks in more than 20 countries within two weeks last a median of 40 days. Among old Billboard hits charting again on Spotify, global reach is mostly seasonal: 10 of the 16 on 40+ national charts are Christmas songs.

## Hosting

The project is hosted using GitHub Pages (https://bilgi-ie-421.github.io/ie421-2026-2027-1-termproject-byte-me/).
