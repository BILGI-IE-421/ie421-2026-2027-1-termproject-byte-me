"""Make every figure in visuals/ and the small summary tables behind them.

Run from the repository root (after preprocess.py):  python scripts/figures.py

Figures (one job each):
    Q1  fig1_lifespan_trend.png        trend over time      (Billboard)
    Q1  fig2_lifespan_distribution.png distribution         (Billboard)
    Q1  fig3_tier_comparison.png       comparison of groups (Billboard)
    Q2  fig4_overlap_map.html          advanced: choropleth (Spotify), interactive
    Q3  fig5_reach_vs_longevity.png    relationship         (Spotify)
    Q3  fig6_matched_songs.html        interactive scatter  (Billboard x Spotify join)
Every number quoted on the site is written to data/site_numbers.json.
"""
import json

import matplotlib
matplotlib.use("Agg")                      # draw to files, no window
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from common import (BILLBOARD_LAST_DEBUT_YEAR, BILLBOARD_SOURCE, BLUE, COUNTRIES, GREY,
                    PROC, SPOTIFY_SOURCE, SUMMARY, VERMILION, VISUALS)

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


def save_plotly_html(traces, layout, filename):
    """Save an interactive Plotly figure as a stand-alone HTML page.

    A Plotly figure is a list of traces plus a layout; plotly.js (loaded from
    the Plotly CDN) draws it in the browser. index.html embeds the page in an iframe.
    """
    html = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><title>{filename}</title>
<script src="https://cdn.plot.ly/plotly-4.1.1.min.js"></script>
<style>body{{margin:0;font-family:Arial,sans-serif}}#chart{{width:100%;height:100vh}}</style>
</head><body><div id="chart"></div>
<script>
Plotly.newPlot("chart", {json.dumps(traces)}, {json.dumps(layout)},
               {{"responsive": true, "displaylogo": false,
                 "modeBarButtonsToRemove": ["select2d", "lasso2d", "toImage"]}});
</script></body></html>
"""
    (VISUALS / filename).write_text(html, encoding="utf-8")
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
    for era, colour in ERA_COLOURS.items():
        weeks = songs.loc[songs["era"] == era, "total_weeks"]
        share = np.histogram(weeks.clip(upper=52), bins=bins)[0] / len(weeks) * 100
        ax.step(np.arange(1, 53), share, where="mid", color=colour, linewidth=2,
                label=f"{era} debuts (n = {len(weeks):,})")
        key = era.replace("-", "_")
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

    fig, ax = plt.subplots(figsize=(10, 5.2))
    fig.subplots_adjust(top=0.85, bottom=0.16, left=0.07, right=0.97)
    width = 0.36
    for i, (era, colour) in enumerate(ERA_COLOURS.items()):
        part = table[table["era"] == era]
        x = np.arange(len(tiers)) + (i - 0.5) * width
        err = [part["median_weeks"] - part["ci_low"], part["ci_high"] - part["median_weeks"]]
        ax.bar(x, part["median_weeks"], width=width - 0.03, color=colour, label=f"{era} debuts")
        ax.errorbar(x, part["median_weeks"], yerr=err, fmt="none", ecolor="#333333",
                    elinewidth=1, capsize=3)
        for xi, (_, r) in zip(x, part.iterrows()):
            ax.text(xi, r["ci_high"] + 0.6, f"{r['median_weeks']:.0f} wk", ha="center", fontsize=9)
    ax.set_xticks(np.arange(len(tiers)),
                  ["Peaked in the Top 10", "Peaked at No. 11-50", "Peaked at No. 51-100"])
    ax.set_ylim(0, 32)
    ax.set_ylabel("Median weeks on the chart")
    ax.legend(loc="upper right", frameon=False, fontsize=9)
    finish(fig, "Streaming split the chart: top hits last longer, lower-chart songs last one week",
           "Median weeks on chart by highest position reached; error bars = 95% bootstrap CI",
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


# label positions (lat, lon) for the countries annotated on the map
MAP_LABELS = {"TR": (39, 35), "NG": (9, 8), "JP": (37, 139), "IN": (22, 79),
              "BR": (-10, -52), "US": (39, -98), "GB": (56, -22)}


def fig4_map(table):
    hover = [f"<b>{r.name}</b><br>Overlap with Global Top 50: {r.overlap_pct:.1f}%"
             f"<br>Songs shared with Global, per week: {r.shared_songs:.1f} of 50"
             f"<br>Most similar country: {COUNTRIES[r.closest_country][1]} ({r.closest_overlap_pct:.0f}%)"
             f"<br>Songs charting only here: {r.local_only_pct:.0f}%"
             for r in table.itertuples()]
    choropleth = {"type": "choropleth", "locationmode": "ISO-3", "locations": list(table["iso3"]),
                  "z": [round(v, 2) for v in table["overlap_pct"]], "text": hover,
                  "hovertemplate": "%{text}<extra></extra>",
                  # one hue, light = little overlap, dark = a lot (ColorBrewer Blues)
                  "colorscale": [[0, "#eaf2fb"], [0.25, "#c6dbef"], [0.5, "#6baed6"],
                                 [0.75, "#2171b5"], [1, "#08306b"]],
                  "zmin": 0, "zmax": 45, "marker": {"line": {"color": "white", "width": 0.5}},
                  "colorbar": {"title": {"text": "Overlap with<br>Global Top 50"},
                               "ticksuffix": "%", "len": 0.7}}
    labels = {"type": "scattergeo", "mode": "text", "hoverinfo": "skip", "showlegend": False,
              "lat": [MAP_LABELS[c][0] for c in MAP_LABELS],
              "lon": [MAP_LABELS[c][1] for c in MAP_LABELS],
              "text": [f"<b>{COUNTRIES[c][1]} {table.loc[c, 'overlap_pct']:.1f}%</b>" for c in MAP_LABELS],
              "textfont": {"size": 11, "color": "#111111",
                           "shadow": "1px 1px 2px white, -1px -1px 2px white"}}
    layout = {"title": {"text": "<b>English-speaking markets mirror the Global chart;<br>"
                                "Türkiye, Nigeria and India barely share a song with it</b><br>"
                                "<span style='font-size:12px'>Average weekly Jaccard overlap between "
                                "each country's Spotify Top 50 and the Global Top 50. Hover a country "
                                "for details; scroll to zoom.</span>",
                        "x": 0.01, "font": {"size": 15}},
              "geo": {"projection": {"type": "natural earth"}, "showframe": False,
                      "showcoastlines": False, "showland": True, "landcolor": "#CFCFCF",
                      "showcountries": True, "countrycolor": "white"},
              "margin": {"l": 10, "r": 10, "t": 100, "b": 40},
              "annotations": [{"text": SPOTIFY_SOURCE + " Grey: not among the 72 national charts.",
                               "x": 0, "y": -0.04, "xref": "paper", "yref": "paper",
                               "showarrow": False, "font": {"size": 10, "color": "#555555"}}]}
    save_plotly_html([choropleth, labels], layout, "fig4_overlap_map.html")


# --------------------------------------------------------------------------
# Q3  How does multi-country presence shape success and longevity?
# --------------------------------------------------------------------------
def fig5_reach(tracks):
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

    fig, ax = plt.subplots(figsize=(10, 5.2))
    fig.subplots_adjust(top=0.85, bottom=0.16, left=0.08, right=0.97)
    jitter = np.exp(RNG.uniform(-0.12, 0.12, len(usable)))   # spread the integer columns a little
    ax.scatter(usable["early_countries"] * jitter, usable["days_180"], s=6, color=GREY,
               alpha=0.15, linewidths=0, label="One track")
    err = [table["median_days"] - table["ci_low"], table["ci_high"] - table["median_days"]]
    ax.errorbar(table["median_countries"], table["median_days"], yerr=err, color=BLUE,
                linewidth=2, marker="o", markersize=6, capsize=3,
                label="Median per reach group (95% CI)")
    ax.annotate(f"1 country: median {NUMBERS['q3_median_days_1']:.0f} days",
                xy=(1, NUMBERS["q3_median_days_1"]), xytext=(1.25, 2.2), fontsize=9,
                arrowprops=dict(arrowstyle="-", color="#444444"))
    ax.annotate(f"21+ countries: median {NUMBERS['q3_median_days_21plus']:.0f} days",
                xy=(table.iloc[-1]["median_countries"], NUMBERS["q3_median_days_21plus"]),
                xytext=(9, 3.2), fontsize=9, arrowprops=dict(arrowstyle="-", color="#444444"))
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xticks([1, 2, 3, 5, 10, 20, 40, 70], ["1", "2", "3", "5", "10", "20", "40", "70"])
    ax.set_yticks([1, 2, 5, 10, 20, 50, 100, 180], ["1", "2", "5", "10", "20", "50", "100", "180"])
    ax.minorticks_off()
    ax.set_xlabel("National charts entered in the first 14 days (log scale)")
    ax.set_ylabel("Days on any national chart in the\nfirst 180 days (log scale)")
    legend = ax.legend(loc="lower right", frameon=False, fontsize=9)
    legend.legend_handles[0].set_alpha(0.6)              # make the faint dot visible in the legend
    finish(fig, f"Songs that cross borders early last longer: {NUMBERS['q3_median_days_1']:.0f} days "
                f"for local songs, {NUMBERS['q3_median_days_21plus']:.0f} for 21+ countries",
           f"{len(usable):,} Spotify tracks first seen {first_seen.min():%Y-%m-%d} to "
           f"{first_seen.max():%Y-%m-%d}, each followed "
           f"for 180 days; points jittered horizontally",
           SPOTIFY_SOURCE, "fig5_reach_vs_longevity.png")


def fig6_matches(songs):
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

    traces = []
    for is_holiday, colour, name in [(False, BLUE, "Other songs"), (True, VERMILION, "Christmas songs")]:
        part = matches[matches["holiday"] == is_holiday]
        jitter = np.exp(RNG.uniform(-0.05, 0.05, len(part)))   # separate identical points
        traces.append({
            "type": "scatter", "mode": "markers", "name": f"{name} ({len(part)})",
            "x": [round(v, 3) for v in part["total_weeks"] * jitter],
            "y": [round(v, 3) for v in part["spotify_countries"] * np.exp(RNG.uniform(-0.05, 0.05, len(part)))],
            "marker": {"color": colour, "size": 9, "opacity": 0.75,
                       "line": {"color": "white", "width": 1}},
            "customdata": part[["song", "artist", "debut_year", "peak", "total_weeks",
                                "spotify_countries"]].values.tolist(),
            "hovertemplate": ("<b>%{customdata[0]}</b><br>%{customdata[1]}<br>"
                              "First Hot 100 entry: %{customdata[2]} (peak No. %{customdata[3]})<br>"
                              "Weeks on Hot 100: %{customdata[4]}<br>"
                              "Spotify national charts 2023-25: %{customdata[5]}<extra></extra>")})
    layout = {"title": {"text": "<b>Past Billboard success says little about global reach today:<br>"
                                f"{NUMBERS['q3_matches_40plus_holiday']} of the {NUMBERS['q3_matches_40plus']} "
                                "old songs on 40+ national charts are Christmas songs</b><br>"
                                f"<span style='font-size:12px'>{len(matches)} Hot 100 songs (debut 1958-2020) "
                                "found again on national Spotify charts in 2023-25.<br>Hover a dot to see the "
                                "song; click the legend to hide a group.</span>",
                        "x": 0.01, "font": {"size": 15}},
              "xaxis": {"title": {"text": "Weeks on the Billboard Hot 100 (log scale)"}, "type": "log",
                        "tickvals": [1, 2, 5, 10, 20, 50, 100], "gridcolor": "#E6E6E6"},
              "yaxis": {"title": {"text": "Spotify national charts, 2023-25 (log)"},
                        "type": "log", "tickvals": [1, 2, 5, 10, 20, 40, 70], "gridcolor": "#E6E6E6"},
              "legend": {"orientation": "h", "y": -0.2, "x": 0, "xanchor": "left", "yanchor": "top"},
              "plot_bgcolor": "white", "hovermode": "closest",
              "margin": {"l": 70, "r": 20, "t": 150, "b": 130},
              "annotations": [{"text": "Source: Billboard Hot 100 (Kaggle, dhruvildave) joined with Top Spotify "
                                       "Songs in 73 Countries (Kaggle, asaniczka)<br>on normalised title + lead "
                                       "artist. Points slightly jittered.",
                               "x": 0, "y": -0.3, "yanchor": "top", "align": "left", "xref": "paper", "yref": "paper", "xanchor": "left",
                               "showarrow": False, "font": {"size": 10, "color": "#555555"}}]}
    save_plotly_html(traces, layout, "fig6_matched_songs.html")


def main():
    VISUALS.mkdir(exist_ok=True)
    songs = load_billboard()
    fig1_trend(songs)
    fig2_distribution(songs)
    fig3_tiers(songs)
    fig4_map(q2_table())
    fig5_reach(pd.read_csv(PROC / "spotify_tracks.csv"))
    fig6_matches(songs)
    with open(SUMMARY / "site_numbers.json", "w", encoding="utf-8") as f:
        json.dump(NUMBERS, f, indent=2, ensure_ascii=False)
    print("saved data/site_numbers.json")


if __name__ == "__main__":
    main()
