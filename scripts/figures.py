"""Compute every number on the site, the small summary tables behind the charts,
and static PNG versions of the three Billboard figures.

Run from the repository root (after preprocess.py):  python scripts/figures.py
Then run scripts/site_charts.py, which turns the tables in data/ into the
interactive charts on the website (visuals/site_charts.js).

Outputs:
    Q1  fig1_lifespan_trend.png        trend over time      (+ data/q1_annual_median.csv)
    Q1  fig2_lifespan_distribution.png distribution         (+ data/q1_lifespan_distribution.csv)
    Q1  fig3_tier_comparison.png       comparison of groups (+ data/q1_tier_medians.csv)
    Q2  data/q2_country_overlap.csv, data/q2_monthly_overlap.csv   (map on the site)
    Q3  data/q3_reach_groups.csv                                   (table on the site)
    Q3  data/q3_billboard_spotify_matches.csv                      (scatter and tree on the site)
Every number quoted on the site is written to data/site_numbers.json.
"""
import json

import matplotlib
matplotlib.use("Agg")                      # draw to files, no window
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from common import (BILLBOARD_LAST_DEBUT_YEAR, BILLBOARD_SOURCE, BLUE, COUNTRIES, GREY,
                    PROC, SUMMARY, VERMILION, VISUALS)

RNG = np.random.default_rng(421)           # fixed seed: same bootstrap result every run
NUMBERS = {}                               # every number used in the site text
ERAS = {"1990-2004": (1990, 2004), "2015-2020": (2015, 2020)}
ERA_COLOURS = {"1990-2004": BLUE, "2015-2020": VERMILION}

plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.grid": True, "grid.color": "#E6E6E6", "grid.linewidth": 0.8,
                     "axes.axisbelow": True})


# --------------------------------------------------------------------------
# helpers
# --------------------------------------------------------------------------
def median_ci(values, n_boot=1000):
    """Median and its 95% bootstrap confidence interval (resample, take median, repeat)."""
    values = np.asarray(values)
    boots = [np.median(RNG.choice(values, size=len(values))) for _ in range(n_boot)]
    return np.median(values), np.percentile(boots, 2.5), np.percentile(boots, 97.5)


def finish(fig, title, subtitle, source, filename):
    """Active title on top, source line at the bottom, then save to visuals/."""
    fig.suptitle(title, x=0.01, ha="left", fontsize=13, fontweight="bold")
    fig.text(0.01, 0.91, subtitle, ha="left", fontsize=9.5, color="#444444")
    fig.text(0.01, 0.01, source, ha="left", fontsize=8, color="#555555")
    fig.savefig(VISUALS / filename, dpi=180)
    plt.close(fig)
    print(f"saved visuals/{filename}")


# --------------------------------------------------------------------------
# Q1  How has the typical lifespan of a Billboard hit changed?
# --------------------------------------------------------------------------
def load_billboard():
    songs = pd.read_csv(PROC / "billboard_songs.csv", parse_dates=["debut_date"])
    # Right-censoring: the data end in Nov 2021, so 2021 debuts cannot finish their run.
    songs = songs[songs["debut_year"] <= BILLBOARD_LAST_DEBUT_YEAR]
    songs["era"] = None
    for name, (start, end) in ERAS.items():
        songs.loc[songs["debut_year"].between(start, end), "era"] = name
    NUMBERS["q1_songs"] = len(songs)
    return songs


def fig1_trend(songs):
    rows = [(year, *median_ci(g["total_weeks"]), len(g)) for year, g in songs.groupby("debut_year")]
    trend = pd.DataFrame(rows, columns=["debut_year", "median_weeks", "ci_low", "ci_high", "songs"])
    trend.to_csv(SUMMARY / "q1_annual_median.csv", index=False)
    decade = songs.groupby(songs["debut_year"] // 10 * 10)["total_weeks"].median()
    NUMBERS["q1_median_1960s"] = float(decade[1960])
    NUMBERS["q1_peak_year"] = int(trend.loc[trend["median_weeks"].idxmax(), "debut_year"])
    NUMBERS["q1_peak_weeks"] = float(trend["median_weeks"].max())
    NUMBERS["q1_median_2020"] = float(trend.set_index("debut_year").loc[2020, "median_weeks"])

    fig, ax = plt.subplots(figsize=(10, 5.2))
    fig.subplots_adjust(top=0.85, bottom=0.16, left=0.07, right=0.97)
    ax.fill_between(trend["debut_year"], trend["ci_low"], trend["ci_high"],
                    color=BLUE, alpha=0.18, linewidth=0, label="95% confidence interval")
    ax.plot(trend["debut_year"], trend["median_weeks"], color=BLUE, linewidth=2,
            label="Median weeks on chart")
    ax.axvline(2012, color=GREY, linewidth=1)
    ax.text(2011.5, 23.2, "2012: on-demand streams\ncounted in the Hot 100", ha="right",
            va="top", fontsize=8.5, color="#444444")
    ax.annotate(f"1960s: {decade[1960]:.0f} weeks", xy=(1965, 7), xytext=(1962, 14),
                arrowprops=dict(arrowstyle="-", color="#444444"), fontsize=9)
    ax.annotate(f"{NUMBERS['q1_peak_year']}: {NUMBERS['q1_peak_weeks']:.0f} weeks",
                xy=(NUMBERS["q1_peak_year"], NUMBERS["q1_peak_weeks"]), xytext=(1986, 22.5),
                arrowprops=dict(arrowstyle="-", color="#444444"), fontsize=9)
    ax.annotate(f"2020: {NUMBERS['q1_median_2020']:.0f} weeks",
                xy=(2020, NUMBERS["q1_median_2020"]), xytext=(2013.5, 1.2), fontsize=9,
                arrowprops=dict(arrowstyle="-", color="#444444"))
    ax.set_xlim(1958, 2021)
    ax.set_ylim(0, 25)
    ax.set_xlabel("Year the song first entered the Hot 100")
    ax.set_ylabel("Median weeks on the chart")
    ax.legend(loc="upper left", frameon=False, fontsize=9)
    finish(fig, "The typical Hot 100 song lasted longest around 2001, then fell to two weeks by 2020",
           f"Median distinct chart weeks per song, by debut year (n = {len(songs):,} songs, 1958-2020 debuts); "
           "band = 95% bootstrap CI of the median",
           BILLBOARD_SOURCE, "fig1_lifespan_trend.png")


def fig2_distribution(songs):
    fig, ax = plt.subplots(figsize=(10, 5.2))
    fig.subplots_adjust(top=0.85, bottom=0.16, left=0.07, right=0.97)
    bins = np.arange(0.5, 53.5, 1)                   # one bar per week, 1-52
    table = pd.DataFrame({"weeks": np.arange(1, 53)})  # the same counts, saved for the site chart
    for era, colour in ERA_COLOURS.items():
        weeks = songs.loc[songs["era"] == era, "total_weeks"]
        counts = np.histogram(weeks.clip(upper=52), bins=bins)[0]
        share = counts / len(weeks) * 100
        ax.step(np.arange(1, 53), share, where="mid", color=colour, linewidth=2,
                label=f"{era} debuts (n = {len(weeks):,})")
        key = era.replace("-", "_")
        table[f"songs_{key}"] = counts
        table[f"share_pct_{key}"] = share.round(2)
        NUMBERS[f"q1_n_{key}"] = len(weeks)
        NUMBERS[f"q1_pct_le2_{key}"] = round((weeks <= 2).mean() * 100, 1)
        NUMBERS[f"q1_pct_1wk_{key}"] = round((weeks == 1).mean() * 100, 1)
        NUMBERS[f"q1_pct_20wk_{key}"] = round((weeks == 20).mean() * 100, 1)
        NUMBERS[f"q1_pct_over52_{key}"] = round((weeks > 52).mean() * 100, 1)
    ax.annotate(f"{NUMBERS['q1_pct_le2_2015_2020']:.0f}% of 2015-2020 debuts lasted 2 weeks or less\n"
                f"(vs {NUMBERS['q1_pct_le2_1990_2004']:.0f}% in 1990-2004)",
                xy=(1.3, 30), xytext=(5, 27), fontsize=9,
                arrowprops=dict(arrowstyle="-", color="#444444"))
    ax.annotate("Week 20: Billboard's recurrent rule removes songs\nafter 20 weeks once they fall below No. 50",
                xy=(20, NUMBERS["q1_pct_20wk_1990_2004"]), xytext=(24, 20), fontsize=9,
                arrowprops=dict(arrowstyle="-", color="#444444"))
    table.to_csv(SUMMARY / "q1_lifespan_distribution.csv", index=False)
    ax.set_xlim(0, 53)
    ax.set_ylim(0, 35)
    ax.set_xlabel("Weeks on the Hot 100 per song (songs over 52 weeks shown at 52)")
    ax.set_ylabel("Share of the era's debuts (%)")
    ax.legend(loc="upper right", frameon=False, fontsize=9)
    finish(fig, "In the streaming era, two in five new Hot 100 songs were gone within two weeks",
           "Distribution of chart lifespans for songs that debuted in two eras",
           BILLBOARD_SOURCE, "fig2_lifespan_distribution.png")


def fig3_tiers(songs):
    tiers = ["Top 10", "11-50", "51-100"]
    rows = []
    for era in ERAS:
        for tier in tiers:
            weeks = songs.loc[(songs["era"] == era) & (songs["peak_tier"] == tier), "total_weeks"]
            rows.append((era, tier, *median_ci(weeks), len(weeks)))
    table = pd.DataFrame(rows, columns=["era", "peak_tier", "median_weeks", "ci_low", "ci_high", "songs"])
    table.to_csv(SUMMARY / "q1_tier_medians.csv", index=False)
    for _, r in table.iterrows():
        NUMBERS[f"q1_tier_{r['peak_tier']}_{r['era']}".replace("-", "_").replace(" ", "")] = float(r["median_weeks"])

    recent = songs[songs["era"] == "2015-2020"]
    NUMBERS["q1_album_drop_pct_2015_2020"] = round(recent["album_drop"].mean() * 100, 1)
    NUMBERS["q1_album_drop_median"] = float(recent.loc[recent["album_drop"], "total_weeks"].median())
    NUMBERS["q1_single_release_median"] = float(recent.loc[~recent["album_drop"], "total_weeks"].median())

    draw_fig3(table)


def draw_fig3(table):
    """Dot-and-arrow chart: for each peak tier, an arrow from the 1990-2004 median to the
    2015-2020 median. The arrows point in opposite directions: the chart polarized."""
    tiers = ["51-100", "11-50", "Top 10"]                        # bottom to top
    labels = ["Peaked at\nNo. 51-100", "Peaked at\nNo. 11-50", "Peaked in\nthe Top 10"]
    old = table[table["era"] == "1990-2004"].set_index("peak_tier").loc[tiers]
    new = table[table["era"] == "2015-2020"].set_index("peak_tier").loc[tiers]
    y = np.arange(len(tiers))
    fig, ax = plt.subplots(figsize=(10, 5.2))
    fig.subplots_adjust(top=0.80, bottom=0.16, left=0.13, right=0.97)
    ax.axvspan(-0.5, 3.5, color="#F2F2F2", zorder=0)            # the two poles
    ax.axvspan(25.5, 32, color="#F2F2F2", zorder=0)
    ax.text(1.5, 2.55, "Gone in a week", ha="center", fontsize=9, color="#444444")
    ax.text(28.75, 2.55, "Here for half a year", ha="center", fontsize=9, color="#444444")
    for part, colour, name, face in [(old, BLUE, "1990-2004 debuts", "white"),
                                     (new, VERMILION, "2015-2020 debuts", VERMILION)]:
        err = [part["median_weeks"] - part["ci_low"], part["ci_high"] - part["median_weeks"]]
        ax.errorbar(part["median_weeks"], y, xerr=err, fmt="o", color=colour, markersize=11,
                    markerfacecolor=face, markeredgewidth=2.2, elinewidth=1.2, capsize=4,
                    label=name, zorder=3)
    for yi, a, b in zip(y, old["median_weeks"], new["median_weeks"]):
        ax.annotate("", xy=(b, yi), xytext=(a, yi), zorder=2,
                    arrowprops=dict(arrowstyle="-|>", color="#555555", lw=1.4, shrinkA=9, shrinkB=9))
        ax.text(b, yi + 0.2, f"{b:.0f} wk ({b - a:+.0f})", ha="center", fontsize=9, fontweight="bold")
        ax.text(a, yi - 0.3, f"{a:.0f} wk", ha="center", fontsize=8.5, color="#555555")
    ax.set_yticks(y, labels)
    ax.set_ylim(-0.6, 2.8)
    ax.set_xlim(-0.5, 32)
    ax.set_xticks(range(0, 33, 4))
    ax.grid(axis="y", visible=False)
    ax.set_xlabel("Median weeks on the Hot 100")
    ax.legend(loc="upper left", bbox_to_anchor=(0, 1.13), ncol=2, frameon=False, fontsize=9)
    finish(fig, "Streaming pulled the chart apart: top hits stay longer, the rest vanish",
           "Median weeks on chart by highest position reached; arrows show the change; "
           "error bars = 95% bootstrap CI",
           BILLBOARD_SOURCE, "fig3_tier_comparison.png")


# --------------------------------------------------------------------------
# Q2  How similar are music tastes across countries, and which diverge?
# --------------------------------------------------------------------------
def weekly_overlap():
    """Jaccard similarity of every pair of charts, every week.

    Jaccard = songs both charts share / songs on either chart (0 = nothing shared,
    1 = identical). A country x song matrix times its transpose counts shared songs.
    """
    weekly = pd.read_csv(PROC / "spotify_country_week.csv", parse_dates=["week"])
    codes = sorted(weekly["country"].unique())
    pair_sum = np.zeros((len(codes), len(codes)))
    pair_n = np.zeros((len(codes), len(codes)))
    to_global = []
    for week, chart in weekly.groupby("week"):
        m = pd.crosstab(chart["country"], chart["spotify_id"]).reindex(codes).fillna(0).clip(upper=1)
        present = m.sum(axis=1).to_numpy() > 0
        shared = m.to_numpy() @ m.to_numpy().T
        size = np.diag(shared)
        jaccard = shared / (size[:, None] + size[None, :] - shared + 1e-9)
        both = present[:, None] & present[None, :]
        pair_sum += np.where(both, jaccard, 0)
        pair_n += both
        g = codes.index("GLOBAL")
        for i, c in enumerate(codes):
            if c != "GLOBAL" and present[i] and present[g]:
                to_global.append((week, c, jaccard[i, g], shared[i, g]))
    pairs = pd.DataFrame(pair_sum / np.maximum(pair_n, 1), index=codes, columns=codes)
    to_global = pd.DataFrame(to_global, columns=["week", "country", "jaccard", "shared_songs"])
    return pairs, to_global


def q2_table():
    pairs, to_global = weekly_overlap()
    tracks = pd.read_csv(PROC / "spotify_tracks.csv")
    country_of = pd.read_csv(PROC / "spotify_track_country.csv")
    single = set(tracks.loc[tracks["n_countries"] == 1, "spotify_id"])
    country_of["local_only"] = country_of["spotify_id"].isin(single)
    local_share = country_of.groupby("country")["local_only"].mean() * 100

    nat = pairs.drop(index="GLOBAL", columns="GLOBAL")
    values = nat.to_numpy(copy=True)
    np.fill_diagonal(values, np.nan)                     # a country is not its own neighbour
    nat = pd.DataFrame(values, index=nat.index, columns=nat.columns)
    table = (to_global.groupby("country")
                      .agg(overlap_pct=("jaccard", "mean"), shared_songs=("shared_songs", "mean"),
                           weeks=("week", "nunique"))
                      .assign(overlap_pct=lambda d: d["overlap_pct"] * 100))
    table["closest_country"] = nat.idxmax(axis=1)
    table["closest_overlap_pct"] = nat.max(axis=1) * 100
    table["local_only_pct"] = local_share
    table["name"] = [COUNTRIES[c][1] for c in table.index]
    table["iso3"] = [COUNTRIES[c][0] for c in table.index]
    table = table.sort_values("overlap_pct")
    table.round(2).to_csv(SUMMARY / "q2_country_overlap.csv", index_label="country")

    upper = nat.where(np.triu(np.ones(nat.shape, dtype=bool), 1)).stack()
    NUMBERS["q2_weeks"] = int(to_global["week"].nunique())
    NUMBERS["q2_mean_pair_overlap_pct"] = round(upper.mean() * 100, 1)
    NUMBERS["q2_top_pairs"] = [f"{COUNTRIES[a][1]}-{COUNTRIES[b][1]} {v * 100:.0f}%"
                               for (a, b), v in upper.sort_values(ascending=False).head(5).items()]
    for c in ["TR", "NG", "JP", "IN", "BR", "US", "GB", "CA"]:
        NUMBERS[f"q2_{c}_overlap_pct"] = round(table.loc[c, "overlap_pct"], 1)
        NUMBERS[f"q2_{c}_shared_songs"] = round(table.loc[c, "shared_songs"], 1)
        NUMBERS[f"q2_{c}_local_only_pct"] = round(table.loc[c, "local_only_pct"], 1)
    # Is taste converging? Compare the first and last three months of the window.
    month = to_global.groupby(to_global["week"].dt.to_period("M"))["jaccard"].mean() * 100
    month.round(2).to_csv(SUMMARY / "q2_monthly_overlap.csv", header=["overlap_pct"])
    NUMBERS["q2_first3m_overlap_pct"] = round(month.iloc[:3].mean(), 1)
    NUMBERS["q2_last3m_overlap_pct"] = round(month.iloc[-3:].mean(), 1)
    return table


# --------------------------------------------------------------------------
# Q3  How does multi-country presence shape success and longevity?
# --------------------------------------------------------------------------
def q3_reach(tracks):
    """Q3 numbers: early reach (first 14 days) against days on chart (first 180 days)."""
    usable = tracks[~(tracks["left_censored"] | tracks["right_censored"])].copy()
    groups = ["1", "2", "3-5", "6-10", "11-20", "21+"]
    usable["reach_group"] = pd.cut(usable["early_countries"], [0, 1, 2, 5, 10, 20, 80], labels=groups)
    rows = [(g, *median_ci(part["days_180"]), len(part), part["early_countries"].median())
            for g, part in usable.groupby("reach_group", observed=True)]
    table = pd.DataFrame(rows, columns=["reach_group", "median_days", "ci_low", "ci_high",
                                        "tracks", "median_countries"])
    table.to_csv(SUMMARY / "q3_reach_groups.csv", index=False)
    first_seen = pd.to_datetime(usable["first_date"])
    NUMBERS["q3_tracks"] = len(usable)
    NUMBERS["q3_first_seen_from"] = f"{first_seen.min():%Y-%m-%d}"
    NUMBERS["q3_first_seen_to"] = f"{first_seen.max():%Y-%m-%d}"
    NUMBERS["q3_pct_one_country_start"] = round((usable["early_countries"] == 1).mean() * 100, 1)
    NUMBERS["q3_pct_one_country_ever"] = round((usable["n_countries"] == 1).mean() * 100, 1)
    NUMBERS["q3_median_days_1"] = float(table.iloc[0]["median_days"])
    NUMBERS["q3_median_days_21plus"] = float(table.iloc[-1]["median_days"])
    NUMBERS["q3_n_21plus"] = int(table.iloc[-1]["tracks"])
    NUMBERS["q3_spearman"] = round(usable[["early_countries", "days_180"]].corr("spearman").iloc[0, 1], 2)
    top = usable[usable["early_countries"] > 20]
    NUMBERS["q3_pct_top10_21plus"] = round((top["best_rank"] <= 10).mean() * 100, 1)
    one = usable[usable["early_countries"] == 1]
    NUMBERS["q3_pct_top10_1"] = round((one["best_rank"] <= 10).mean() * 100, 1)


def q3_matches(songs):
    """Q3 join: Billboard songs found again on national Spotify charts in 2023-25."""
    matches = pd.read_csv(PROC / "billboard_spotify_matches.csv")
    matches.to_csv(SUMMARY / "q3_billboard_spotify_matches.csv", index=False)
    unmatched = songs[~songs["song_key"].isin(matches["song_key"])]
    NUMBERS["q3_matches"] = len(matches)
    NUMBERS["q3_matches_holiday"] = int(matches["holiday"].sum())
    NUMBERS["q3_matched_median_weeks"] = float(matches["total_weeks"].median())
    NUMBERS["q3_unmatched_median_weeks"] = float(unmatched["total_weeks"].median())
    NUMBERS["q3_matched_median_countries"] = float(matches["spotify_countries"].median())
    NUMBERS["q3_match_spearman"] = round(matches[["total_weeks", "spotify_countries"]].corr("spearman").iloc[0, 1], 2)
    wide = matches[matches["spotify_countries"] >= 40]
    NUMBERS["q3_matches_40plus"] = len(wide)
    NUMBERS["q3_matches_40plus_holiday"] = int(wide["holiday"].sum())


def main():
    VISUALS.mkdir(exist_ok=True)
    songs = load_billboard()
    fig1_trend(songs)
    fig2_distribution(songs)
    fig3_tiers(songs)
    q2_table()
    q3_reach(pd.read_csv(PROC / "spotify_tracks.csv"))
    q3_matches(songs)
    with open(SUMMARY / "site_numbers.json", "w", encoding="utf-8") as f:
        json.dump(NUMBERS, f, indent=2, ensure_ascii=False)
    print("saved data/site_numbers.json")


if __name__ == "__main__":
    main()
