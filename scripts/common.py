"""Shared settings for every script: folder paths, one date parser, one song key.

Keeping these in one file means dates are parsed the same way and songs are
matched the same way everywhere in the project.
"""
import re
import unicodedata
from pathlib import Path

import pandas as pd

# ---- folders (all relative to the repository root, never hard-coded) -------
ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"              # Kaggle downloads (not committed)
PROC = ROOT / "data" / "processed"       # cleaned tables made by preprocess.py (not committed)
SUMMARY = ROOT / "data"                  # small aggregated CSVs behind the figures (committed)
VISUALS = ROOT / "visuals"               # every figure used on the site

BILLBOARD_CSV = RAW / "billboard" / "charts.csv"
SPOTIFY_CSV = RAW / "spotify" / "universal_top_spotify_songs.csv"

# ---- analysis settings ------------------------------------------------------
DAYFIRST = False                  # every date in both sources is ISO (YYYY-MM-DD)
BILLBOARD_LAST_DEBUT_YEAR = 2020  # chart ends 2021-11-06: 2021 debuts could not finish their run
SPOTIFY_END = "2025-06-11"        # the Kaggle file is updated daily; we freeze the version we analysed
SPOTIFY_TOP_N = 50                # every national Spotify chart is a Top 50

# Okabe-Ito colour-blind-safe palette
BLUE, ORANGE, GREEN, VERMILION, GREY = "#0072B2", "#E69F00", "#009E73", "#D55E00", "#7F7F7F"

BILLBOARD_SOURCE = "Source: Billboard Hot 100 weekly charts, 1958-08-04 to 2021-11-06 (Kaggle, dhruvildave)."
SPOTIFY_SOURCE = ("Source: Top Spotify Songs in 73 Countries, daily Top 50, "
                  "2023-10-18 to 2025-06-11 (Kaggle, asaniczka).")


def parse_date(series: pd.Series) -> pd.Series:
    """Parse a column of dates with the project's single date setting."""
    return pd.to_datetime(series, errors="coerce", dayfirst=DAYFIRST, format="ISO8601")


# ---- song key: how a Billboard song is matched to a Spotify track ----------
_BRACKETS = re.compile(r"[\(\[].*?[\)\]]")                  # "(feat. X)", "[Remix]"
_DASH_SUFFIX = re.compile(r"\s+-\s+.*$")                     # "Song - Remastered 2011"
_FEAT = re.compile(r"\s+(feat\.?|ft\.?|featuring)\s+.*$")    # "Song feat. X"
_ARTIST_SPLIT = re.compile(r"\s*(?:,|&|\+|/|\bfeaturing\b|\bfeat\.?|\bft\.?|\bwith\b|\bx\b)\s*")
_NON_WORD = re.compile(r"[\W_]+")


def _plain(text: str) -> str:
    """Lowercase and strip accents (é -> e, ı -> i) so spellings line up."""
    text = str(text).replace("ı", "i").replace("İ", "i").lower()
    text = unicodedata.normalize("NFKD", text)
    return "".join(ch for ch in text if not unicodedata.combining(ch))


def make_song_key(title, artist):
    """Return 'title|lead artist' in a normalised form, or None if a part is missing.

    Example: ("Blinding Lights", "The Weeknd") -> "blinding lights|the weeknd"
    Only the first (lead) artist is kept, because featured artists are credited
    differently on Billboard and Spotify.
    """
    if pd.isna(title) or pd.isna(artist):
        return None
    t = _plain(title)
    t = _FEAT.sub("", _DASH_SUFFIX.sub("", _BRACKETS.sub(" ", t)))
    t = _NON_WORD.sub(" ", t).strip()
    a = _ARTIST_SPLIT.split(_plain(artist), maxsplit=1)[0]
    a = _NON_WORD.sub(" ", a).strip()
    return f"{t}|{a}" if t and a else None


# ---- the 72 national Spotify markets: ISO-2 code -> (ISO-3 code, name) ----
COUNTRIES = {
    "AE": ("ARE", "United Arab Emirates"), "AR": ("ARG", "Argentina"), "AT": ("AUT", "Austria"),
    "AU": ("AUS", "Australia"), "BE": ("BEL", "Belgium"), "BG": ("BGR", "Bulgaria"),
    "BO": ("BOL", "Bolivia"), "BR": ("BRA", "Brazil"), "BY": ("BLR", "Belarus"),
    "CA": ("CAN", "Canada"), "CH": ("CHE", "Switzerland"), "CL": ("CHL", "Chile"),
    "CO": ("COL", "Colombia"), "CR": ("CRI", "Costa Rica"), "CZ": ("CZE", "Czechia"),
    "DE": ("DEU", "Germany"), "DK": ("DNK", "Denmark"), "DO": ("DOM", "Dominican Republic"),
    "EC": ("ECU", "Ecuador"), "EE": ("EST", "Estonia"), "EG": ("EGY", "Egypt"),
    "ES": ("ESP", "Spain"), "FI": ("FIN", "Finland"), "FR": ("FRA", "France"),
    "GB": ("GBR", "United Kingdom"), "GR": ("GRC", "Greece"), "GT": ("GTM", "Guatemala"),
    "HK": ("HKG", "Hong Kong"), "HN": ("HND", "Honduras"), "HU": ("HUN", "Hungary"),
    "ID": ("IDN", "Indonesia"), "IE": ("IRL", "Ireland"), "IL": ("ISR", "Israel"),
    "IN": ("IND", "India"), "IS": ("ISL", "Iceland"), "IT": ("ITA", "Italy"),
    "JP": ("JPN", "Japan"), "KR": ("KOR", "South Korea"), "KZ": ("KAZ", "Kazakhstan"),
    "LT": ("LTU", "Lithuania"), "LU": ("LUX", "Luxembourg"), "LV": ("LVA", "Latvia"),
    "MA": ("MAR", "Morocco"), "MX": ("MEX", "Mexico"), "MY": ("MYS", "Malaysia"),
    "NG": ("NGA", "Nigeria"), "NI": ("NIC", "Nicaragua"), "NL": ("NLD", "Netherlands"),
    "NO": ("NOR", "Norway"), "NZ": ("NZL", "New Zealand"), "PA": ("PAN", "Panama"),
    "PE": ("PER", "Peru"), "PH": ("PHL", "Philippines"), "PK": ("PAK", "Pakistan"),
    "PL": ("POL", "Poland"), "PT": ("PRT", "Portugal"), "PY": ("PRY", "Paraguay"),
    "RO": ("ROU", "Romania"), "SA": ("SAU", "Saudi Arabia"), "SE": ("SWE", "Sweden"),
    "SG": ("SGP", "Singapore"), "SK": ("SVK", "Slovakia"), "SV": ("SLV", "El Salvador"),
    "TH": ("THA", "Thailand"), "TR": ("TUR", "Türkiye"), "TW": ("TWN", "Taiwan"),
    "UA": ("UKR", "Ukraine"), "US": ("USA", "United States"), "UY": ("URY", "Uruguay"),
    "VE": ("VEN", "Venezuela"), "VN": ("VNM", "Vietnam"), "ZA": ("ZAF", "South Africa"),
}
