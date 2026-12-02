"""Clean both sources, reshape them, and join them at song level.

Run from the repository root:  python scripts/preprocess.py

Inputs  (made by download_data.py):
    data/raw/billboard/charts.csv
    data/raw/spotify/universal_top_spotify_songs.csv
Outputs (data/processed/, regenerated, not committed):
    billboard_clean.csv          cleaned weekly Billboard rows (used by eda.ipynb)
    billboard_songs.csv          one row per Billboard song (Q1)
    spotify_country_week.csv     each country's Top 50 at the end of every week (Q2)
    spotify_track_country.csv    which national charts each track entered (Q2, Q3)
    spotify_tracks.csv           one row per Spotify track on national charts (Q3)
    billboard_spotify_matches.csv  Billboard songs found again on Spotify 2023-25 (Q3 join)
    cleaning_log.txt             row counts before and after every cleaning step
"""
import pandas as pd

from common import (BILLBOARD_CSV, PROC, SPOTIFY_CSV, SPOTIFY_END, SPOTIFY_TOP_N,
                    make_song_key, parse_date)

LOG = []


def log(message):
    """Print a cleaning step and keep it for cleaning_log.txt."""
    print(message)
    LOG.append(message)


# --------------------------------------------------------------------------
# Billboard Hot 100: weekly rows -> one row per song
# --------------------------------------------------------------------------
def clean_billboard():
    bb = pd.read_csv(BILLBOARD_CSV)
    log(f"Billboard raw rows: {len(bb):,}")
    bb = bb.rename(columns={"last-week": "last_week", "peak-rank": "peak_rank",
                            "weeks-on-board": "weeks_on_board"})
    bb["date"] = parse_date(bb["date"])
    bb["song"] = bb["song"].str.strip()
    bb["artist"] = bb["artist"].str.strip()
    # last_week is empty for new entries and re-entries: expected, column not used.

    # 13 song-weeks appear twice in the same week (source quirk): keep the better rank.
    before = len(bb)
    bb = bb.sort_values("rank").drop_duplicates(["date", "song", "artist"], keep="first")
    log(f"Billboard duplicate song-weeks removed: {before - len(bb)}")

    # A song is one Billboard credit: exact title + exact artist string.
    bb["song_id"] = bb["song"] + " | " + bb["artist"]
    bb.sort_values(["date", "rank"]).to_csv(PROC / "billboard_clean.csv", index=False)
    songs = (bb.groupby("song_id", as_index=False)
               .agg(song=("song", "first"), artist=("artist", "first"),
                    debut_date=("date", "min"), last_date=("date", "max"),
                    total_weeks=("date", "nunique"),    # lifespan = distinct chart weeks
                    peak=("rank", "min")))
    songs["debut_year"] = songs["debut_date"].dt.year
    songs["peak_tier"] = pd.cut(songs["peak"], bins=[0, 10, 50, 100],
                                labels=["Top 10", "11-50", "51-100"])
    songs["song_key"] = [make_song_key(s, a) for s, a in zip(songs["song"], songs["artist"])]

    # Album drop: 3 or more songs by the same lead artist debut in the same week.
    songs["lead_artist"] = songs["song_key"].str.split("|").str[1]
    same_week = songs.groupby(["debut_date", "lead_artist"])["song"].transform("count")
    songs["album_drop"] = same_week >= 3

    songs.to_csv(PROC / "billboard_songs.csv", index=False)
    log(f"Billboard songs: {len(songs):,} (debuts {songs['debut_year'].min()}-{songs['debut_year'].max()})")
    return songs


# --------------------------------------------------------------------------
# Spotify daily Top 50s: clean, then reshape for Q2 and Q3
# --------------------------------------------------------------------------
def clean_spotify():
    cols = ["spotify_id", "name", "artists", "daily_rank", "country", "snapshot_date"]
    sp = pd.read_csv(SPOTIFY_CSV, usecols=cols, dtype={"country": "string"})
    log(f"Spotify raw rows: {len(sp):,}")

    sp["date"] = parse_date(sp["snapshot_date"])
    sp = sp[sp["date"] <= SPOTIFY_END]                    # freeze the analysed version
    sp["country"] = sp["country"].fillna("GLOBAL")         # empty country = Global Top 50
    sp = sp[sp["daily_rank"].between(1, SPOTIFY_TOP_N)]
    before = len(sp)
    sp = sp.sort_values("daily_rank").drop_duplicates(["spotify_id", "country", "date"])
    log(f"Spotify duplicate track-country-days removed: {before - len(sp)}")
    log(f"Spotify clean rows: {len(sp):,}; {sp['country'].nunique() - 1} countries + GLOBAL; "
        f"{sp['date'].min().date()} to {sp['date'].max().date()}")

    # Q2 input: every country's chart on the last available day of each week.
    sp["week"] = sp["date"].dt.to_period("W-SUN").dt.start_time
    last_day = sp.groupby(["country", "week"])["date"].transform("max")
    weekly = sp.loc[sp["date"] == last_day, ["country", "week", "spotify_id"]]
    weekly.to_csv(PROC / "spotify_country_week.csv", index=False)
    log(f"Weekly snapshots: {weekly['week'].nunique()} weeks, {len(weekly):,} rows")

    # From here on: national charts only (the Global chart is a mix of all markets).
    nat = sp[sp["country"] != "GLOBAL"]
    pairs = nat[["spotify_id", "country"]].drop_duplicates()
    pairs.to_csv(PROC / "spotify_track_country.csv", index=False)

    # Q3 input: one row per track.
    tracks = (nat.groupby("spotify_id", as_index=False)
                 .agg(name=("name", "first"), artists=("artists", "first"),
                      first_date=("date", "min"), last_date=("date", "max"),
                      n_countries=("country", "nunique"), best_rank=("daily_rank", "min")))
    nat = nat.merge(tracks[["spotify_id", "first_date"]], on="spotify_id")
    age = (nat["date"] - nat["first_date"]).dt.days         # days since first appearance

    # Early reach: national charts entered in the first 14 days.
    early = nat[age < 14].groupby("spotify_id")["country"].nunique().rename("early_countries")
    # Longevity: days on at least one national chart within 180 days of first appearance.
    # Every track gets the same 180-day window, so recent tracks are not cut short.
    days = nat[age < 180].groupby("spotify_id")["date"].nunique().rename("days_180")
    tracks = tracks.join(early, on="spotify_id").join(days, on="spotify_id")

    start, end = nat["date"].min(), nat["date"].max()
    # Left-censored: already charting when the data starts, so the real debut is unknown.
    tracks["left_censored"] = tracks["first_date"] < start + pd.Timedelta(days=14)
    # Right-censored: fewer than 180 days of data left after the first appearance.
    tracks["right_censored"] = tracks["first_date"] > end - pd.Timedelta(days=179)
    tracks["song_key"] = [make_song_key(n, str(a).split(",")[0])
                          for n, a in zip(tracks["name"], tracks["artists"])]
    tracks.to_csv(PROC / "spotify_tracks.csv", index=False)
    usable = ~(tracks["left_censored"] | tracks["right_censored"])
    log(f"Spotify tracks on national charts: {len(tracks):,}; usable for Q3: {usable.sum():,}")
    return tracks, pairs


# --------------------------------------------------------------------------
# Join: the two sources share no dates, so we match songs, not weeks
# --------------------------------------------------------------------------
# Seasonal songs are flagged by their title, because they return to the charts every December.
HOLIDAY = (r"christmas|xmas|santa|jingle|sleigh|mistletoe|let it snow|snowman|frosty|rudolph|"
           r"navidad|winter wonderland|silent night|little drummer|holly|merry|silver bells|"
           r"underneath the tree|most wonderful time|happy holiday|deck the halls|holy night")


def join_sources(songs, tracks, pairs):
    # Spotify side: a song can have several Spotify IDs (versions); count countries per song.
    sp = pairs.merge(tracks[["spotify_id", "song_key"]], on="spotify_id").dropna(subset=["song_key"])
    sp_songs = sp.groupby("song_key").agg(spotify_countries=("country", "nunique"),
                                          spotify_versions=("spotify_id", "nunique"))

    # Billboard side: a key can match several credits (e.g. a re-recording); keep the longest run.
    bb = (songs.dropna(subset=["song_key"]).sort_values("total_weeks", ascending=False)
               .drop_duplicates("song_key"))
    bb = bb[bb["debut_year"] <= 2020]

    matches = bb.merge(sp_songs, left_on="song_key", right_index=True, how="inner")
    matches["holiday"] = matches["song"].str.lower().str.contains(HOLIDAY)
    matches = matches[["song", "artist", "debut_year", "total_weeks", "peak", "peak_tier",
                       "spotify_countries", "spotify_versions", "holiday", "song_key"]]
    matches.to_csv(PROC / "billboard_spotify_matches.csv", index=False)
    log(f"Join on song_key: {len(matches):,} Billboard songs (debut <= 2020) "
        f"also on a national Spotify chart in 2023-25 ({matches['holiday'].sum()} holiday songs)")


def main():
    PROC.mkdir(parents=True, exist_ok=True)
    songs = clean_billboard()
    tracks, pairs = clean_spotify()
    join_sources(songs, tracks, pairs)
    (PROC / "cleaning_log.txt").write_text("\n".join(LOG) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
