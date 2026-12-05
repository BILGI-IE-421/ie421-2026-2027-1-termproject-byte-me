# Data Card

> Raw files are never committed (`data/raw/` and `data/processed/` are in `.gitignore`).
> `python scripts/download_data.py` recreates `data/raw/`; `python scripts/preprocess.py` recreates `data/processed/`.
> Every cleaning step and its row count is printed and saved to `data/processed/cleaning_log.txt`.

---

## Dataset 1: Billboard Hot 100 since 1958 (`charts.csv`)

* **Source and URL:** Kaggle, Dhruvil Dave, "Billboard The Hot 100 Songs" (https://www.kaggle.com/datasets/dhruvildave/billboard-the-hot-100-songs)
* **License:** CC0: Public Domain
* **Date accessed:** 2026-11-17
* **Time range and granularity:** 1958-08-04 to 2021-11-06; one row per song per weekly chart (Top 100). 3,301 weekly charts.
* **Size:** 330,087 rows x 7 columns (`date`, `rank`, `song`, `artist`, `last-week`, `peak-rank`, `weeks-on-board`).
* **Units:** `rank`, `peak-rank` = chart position (1 = best); `weeks-on-board` = weeks, as counted by Billboard; `date` = chart issue date (ISO, no time zone).
* **Columns used:** `date`, `rank`, `song`, `artist` (`peak-rank` and `weeks-on-board` are kept for the EDA notebook only).
* **Known issues:**
  * No song identifier: a song is identified by its exact `song` + `artist` text.
  * `last-week` is empty for 32,312 rows: these are new entries and re-entries, so the gaps are expected. The column is not used.
  * 13 song-weeks appear twice in the same chart; 13 charts have 99 rows instead of 100; 29 rank positions appear twice in the same week (source quirks).
  * Christmas songs re-enter the chart every December, so their lifespan counts weeks from many years.
  * Chart rules changed over time (recurrent removal since 1991; songs without a commercial single admitted in December 1998; streams counted from 2007, on-demand streams from 2012).
* **Cleaning decisions and why:**
  * Parsed `date` with the single helper `parse_date` in `scripts/common.py` (`DAYFIRST = False`; all dates are ISO `YYYY-MM-DD`).
  * Renamed `last-week`, `peak-rank`, `weeks-on-board` to `last_week`, `peak_rank`, `weeks_on_board`; stripped spaces from `song` and `artist`.
  * Removed the 13 duplicate song-weeks, keeping the better rank, so a song is counted once per week.
  * Created `song_id = song + " | " + artist`.
  * Reshaped to one row per song (`groupby("song_id")`): `debut_date`, `last_date`, `total_weeks` (number of distinct chart weeks, our lifespan measure), `peak` (best rank), `debut_year`, `peak_tier` (Top 10 / 11-50 / 51-100).
  * `album_drop` = True when 3 or more songs by the same lead artist debuted in the same week.
  * `song_key` = normalized title + lead artist (lowercase, accents removed, bracketed parts such as "(feat. X)" and " - Remastered" suffixes removed) for the join.
  * **Excluded at analysis time (right-censoring):** songs that debuted in 2021, because the data end in November 2021 and their runs were not finished. 29,134 of 29,681 songs remain.
* **Outputs:** `data/processed/billboard_clean.csv` (weekly rows), `data/processed/billboard_songs.csv` (one row per song).

---

## Dataset 2: Top Spotify Songs in 73 Countries (`universal_top_spotify_songs.csv`)

* **Source and URL:** Kaggle, Asaniczka, "Top Spotify Songs in 73 Countries (Daily Updated)" (https://www.kaggle.com/datasets/asaniczka/top-spotify-songs-in-73-countries-daily-updated)
* **License:** ODC Attribution License (ODC-By)
* **Date accessed:** 2026-11-17
* **Version:** the dataset is updated daily. We analyse the version that ends on 2025-06-11; `preprocess.py` drops any later rows so a new download gives the same results (`SPOTIFY_END` in `scripts/common.py`).
* **Time range and granularity:** 2023-10-18 to 2025-06-11; daily Top 50 for 72 national markets plus the Global chart (the "73" in the dataset name).
* **Size:** 2,110,316 rows x 25 columns (raw).
* **Units:** `daily_rank` = chart position (1-50); `snapshot_date` = chart day (ISO; the source does not document a time zone); `country` = ISO 3166-1 alpha-2 code.
* **Columns used:** `spotify_id`, `name`, `artists`, `daily_rank`, `country`, `snapshot_date`. The other 19 columns (audio features, popularity, album data, movements) are not needed for our questions and are not read.
* **Known issues:**
  * An empty `country` means the Global Top 50, not a missing value.
  * `spotify_id` identifies a track version: a song can have several ids (for example explicit and clean versions).
  * `artists` holds all credited artists in one comma-separated string.
  * The Spotify window does not overlap with Billboard (which ends in November 2021).
  * The raw file is larger than 50 MB and cannot be committed.
* **Cleaning decisions and why:**
  * Filled the empty `country` with `"GLOBAL"`; national analyses exclude it.
  * Parsed `snapshot_date` with the same `parse_date` helper; kept ranks 1-50 only; checked for duplicate `(spotify_id, country, date)` rows (none found).
  * **Weekly snapshots (Q2):** for every country and week we keep the chart of the last available day, giving 87 weeks. Comparing whole weeks avoids counting the same chart seven times.
  * **Track table (Q3, national charts only):** one row per `spotify_id` with `first_date`, `n_countries` (national charts ever entered), `best_rank`, `early_countries` (national charts entered in the first 14 days) and `days_180` (days on any national chart in the first 180 days). Measuring reach in the first 14 days stops long-lived songs from scoring high on reach just because they had time to spread.
  * **Excluded from Q3 (censoring):** tracks first seen in the first 14 days of the data (they may have started earlier) and tracks first seen less than 180 days before the end. 15,885 of 24,979 tracks remain.
* **Outputs:** `data/processed/spotify_country_week.csv`, `spotify_track_country.csv`, `spotify_tracks.csv`.

---

## Join: Billboard x Spotify

* **Key:** `song_key` (normalized title + lead artist), because the two sources share songs but not dates.
* **Billboard side:** songs that debuted up to 2020; when several Billboard credits share a key (for example a re-recording), the one with the longest run is kept.
* **Spotify side:** all versions of a song are pooled and the number of national charts it entered in 2023-25 is counted.
* **Result:** 431 Billboard songs appear on at least one national Spotify chart in 2023-25 (`data/processed/billboard_spotify_matches.csv`). 33 are flagged as Christmas songs by keywords in the title.
* **Limits:** versions with different titles are missed; re-recordings are merged with originals; keyword flags can miss seasonal songs with neutral titles.

---

## Aggregated files in `data/` (committed, made by `scripts/figures.py`; `scripts/site_charts.py` draws the site charts from them)

| File | What it holds | Figure |
|---|---|---|
| `q1_annual_median.csv` | Median weeks and 95% bootstrap CI by debut year | Figure 1 |
| `q1_lifespan_distribution.csv` | Number and share of 1990-2004 and 2015-2020 debuts that lasted 1, 2, ... 52+ weeks | Figure 2 |
| `q1_tier_medians.csv` | Median weeks by peak tier and era, with 95% CI | Figure 3 |
| `q2_country_overlap.csv` | Each country's overlap with the Global Top 50, closest country, local-only share | Figure 4 |
| `q2_monthly_overlap.csv` | Monthly average overlap with the Global Top 50 | text (Q2) |
| `q3_reach_groups.csv` | Median days on chart by early reach group, with 95% CI | table (Q3) |
| `q3_billboard_spotify_matches.csv` | The 431 joined songs | Figures 5 and 6 |
| `site_numbers.json` | Every number quoted on the website | all |
