"""Turn the small summary tables in data/ into the interactive charts on the website.

Run from the repository root:  python scripts/site_charts.py
(no raw data needed: it reads only the committed files in data/)

Output: visuals/site_charts.js, which defines window.BYTEME_FIGS. index.html loads it
and draws every chart with plotly.js. A Plotly figure is a list of traces plus a layout,
so each entry below is {"data": [...], "layout": {...}}.

Figures on the site:
    fig1  trend over time        q1_annual_median.csv          (Billboard)
    fig2  distribution           q1_lifespan_distribution.csv  (Billboard)
    fig3  comparison (polarized) q1_tier_medians.csv           (Billboard)
    fig4  advanced: choropleth   q2_country_overlap.csv        (Spotify)
    fig5  relationship (scatter) q3_billboard_spotify_matches.csv (join)
    fig6  the 40+ "tree"         q3_billboard_spotify_matches.csv (join)
    spark monthly overlap        q2_monthly_overlap.csv        (small chart in the Q2 text)

The colours match the website (dark background, Spotify-style green).
"""
import json
import math

import numpy as np
import pandas as pd

from common import COUNTRIES, SUMMARY, VISUALS

RNG = np.random.default_rng(421)        # fixed seed: the scatter jitter is the same every run

# ---- site palette (same values as the CSS in index.html) --------------------
FONT = "Figtree, 'Helvetica Neue', Arial, sans-serif"
INK = "#f4f4f1"          # main text
MUTED = "#a9a9a6"        # secondary text
GRID = "#2a2a2a"         # hairline grid
OLD = "#8b7cf6"          # 1990-2004 debuts (radio and CD era)
NEW = "#1db954"          # 2015-2020 debuts (streaming era)
XMAS = "#de8f05"         # Christmas songs (Q3): orange of seaborn's "colorblind" palette,
                         # drawn as peppermint candies by the page (CSS pattern #mint)
OTHER = "#9fb4c9"        # other songs (Q3)
PINE = "#1e7a45"         # Christmas branches on the tree
CANDY = "#d62828"        # red-and-white peppermint ornaments on the Christmas branches (decoration only:
                         # the branch colour, PINE vs FROST, is what tells Christmas songs apart)
FROST = "#c3d0de"        # other branches on the tree
SURFACE = "#121212"      # page background, used for marker rings


def base_layout(height, margin, **extra):
    """Shared look: transparent background so every chart sits on the page colour."""
    layout = {
        "height": height,
        "margin": margin,
        "paper_bgcolor": "rgba(0,0,0,0)",
        "plot_bgcolor": "rgba(0,0,0,0)",
        "font": {"family": FONT, "color": MUTED, "size": 13},
        "hoverlabel": {"bgcolor": "#242424", "bordercolor": "#3e3e3e",
                       "font": {"family": FONT, "color": INK, "size": 13}, "align": "left"},
        "showlegend": False,
    }
    layout.update(extra)
    return layout


def axis(title=None, **extra):
    """A recessive axis: hairline grid, no zero line, muted labels."""
    a = {"gridcolor": GRID, "linecolor": "#3d3d3d", "zeroline": False, "ticks": "",
         "tickfont": {"size": 12, "color": MUTED}, "fixedrange": True}
    if title:
        a["title"] = {"text": title, "font": {"size": 13, "color": MUTED}, "standoff": 12}
    a.update(extra)
    return a


def note(x, y, text, ax=0, ay=-30, xref="x", yref="y", **extra):
    """A direct label with a thin pointer line."""
    n = {"x": x, "y": y, "xref": xref, "yref": yref, "text": text, "showarrow": True,
         "ax": ax, "ay": ay, "arrowhead": 0, "arrowwidth": 1, "arrowcolor": "#6b6b6b",
         "font": {"size": 12.5, "color": INK}, "align": "left"}
    n.update(extra)
    return n


# --------------------------------------------------------------------------
# Q1  Billboard Hot 100
# --------------------------------------------------------------------------
def fig1_trend():
    t = pd.read_csv(SUMMARY / "q1_annual_median.csv")
    years = t["debut_year"].tolist()
    band_top = {"type": "scatter", "x": years, "y": t["ci_high"].tolist(), "mode": "lines",
                "line": {"width": 0}, "hoverinfo": "skip"}
    band_low = {"type": "scatter", "x": years, "y": t["ci_low"].tolist(), "mode": "lines",
                "line": {"width": 0}, "fill": "tonexty", "fillcolor": "rgba(244,244,241,0.14)",
                "hoverinfo": "skip"}
    median = {"type": "scatter", "x": years, "y": t["median_weeks"].tolist(), "mode": "lines",
              "line": {"color": INK, "width": 2.5},
              "customdata": t[["ci_low", "ci_high", "songs"]].values.tolist(),
              "hovertemplate": ("<b>Songs that debuted in %{x}</b><br>"
                                "Median: %{y:.0f} weeks on the chart<br>"
                                "95% interval: %{customdata[0]:.0f} to %{customdata[1]:.0f} weeks<br>"
                                "%{customdata[2]:,} songs<extra></extra>")}
    peak = t.loc[t["median_weeks"].idxmax()]
    last = t[t["debut_year"] == 2020].iloc[0]
    era_bands = [
        {"type": "rect", "xref": "x", "yref": "paper", "x0": 1989.5, "x1": 2004.5, "y0": 0, "y1": 1,
         "fillcolor": OLD, "opacity": 0.13, "line": {"width": 0}, "layer": "below"},
        {"type": "rect", "xref": "x", "yref": "paper", "x0": 2014.5, "x1": 2020.5, "y0": 0, "y1": 1,
         "fillcolor": NEW, "opacity": 0.16, "line": {"width": 0}, "layer": "below"},
        {"type": "line", "xref": "x", "yref": "paper", "x0": 2012, "x1": 2012, "y0": 0, "y1": 0.86,
         "line": {"color": "#5a5a5a", "width": 1}},
    ]
    notes = [
        note(1965, 7, "1960s: 7 weeks", ax=10, ay=-46),
        note(int(peak["debut_year"]), float(peak["median_weeks"]),
             f"{int(peak['debut_year'])}: {peak['median_weeks']:.0f} weeks", ax=-70, ay=-14),
        note(2020, float(last["median_weeks"]), f"2020: {last['median_weeks']:.0f} weeks",
             ax=-62, ay=22),
        {"x": 1997, "y": 1.0, "xref": "x", "yref": "paper", "text": "1990–2004 debuts",
         "showarrow": False, "yanchor": "bottom", "font": {"size": 12, "color": MUTED}},
        {"x": 2017.5, "y": 1.0, "xref": "x", "yref": "paper", "text": "2015–20",
         "showarrow": False, "yanchor": "bottom", "font": {"size": 12, "color": MUTED}},
        {"x": 2011.6, "y": 0.86, "xref": "x", "yref": "paper", "xanchor": "right", "yanchor": "top",
         "text": "2012: on-demand<br>streams count", "showarrow": False, "align": "right",
         "font": {"size": 11.5, "color": MUTED}, "name": "wide"},      # hidden on phones
    ]
    layout = base_layout(
        440, {"l": 56, "r": 18, "t": 30, "b": 56},
        xaxis=axis("Year the song first entered the Hot 100", range=[1957.5, 2021],
                   tickvals=list(range(1960, 2021, 10)), showgrid=False),
        yaxis=axis("Median weeks on the chart", range=[0, 25], dtick=5),
        shapes=era_bands, annotations=notes, hovermode="x")
    return {"data": [band_top, band_low, median], "layout": layout}


def fig2_distribution():
    d = pd.read_csv(SUMMARY / "q1_lifespan_distribution.csv")
    traces = []
    for era, colour, fill in [("1990_2004", OLD, "rgba(139,124,246,0.10)"),
                              ("2015_2020", NEW, "rgba(29,185,84,0.12)")]:
        label = era.replace("_", "–")
        n = int(d[f"songs_{era}"].sum())
        traces.append({
            "type": "scatter", "mode": "lines", "x": d["weeks"].tolist(),
            "y": d[f"share_pct_{era}"].tolist(), "name": f"{label} debuts (n = {n:,})",
            "line": {"color": colour, "width": 2.2, "shape": "hvh"},
            "fill": "tozeroy", "fillcolor": fill,
            "customdata": d[f"songs_{era}"].tolist(),
            "hovertemplate": (f"<b>{label} debuts</b><br>"
                              "%{customdata:,} songs lasted %{x} weeks<br>"
                              "= %{y:.1f}% of the era's debuts<extra></extra>")})
    one_wk = float(d.loc[d["weeks"] == 1, "share_pct_2015_2020"].iloc[0])
    wk20 = float(d.loc[d["weeks"] == 20, "share_pct_1990_2004"].iloc[0])
    notes = [
        note(1.3, one_wk, f"{one_wk:.0f}% of 2015–2020 debuts<br>lasted a single week", ax=46, ay=6,
             xanchor="left"),
        note(20, wk20, f"Week 20: Billboard's recurrent rule<br>removes older songs that have slipped",
             ax=40, ay=-4, xanchor="left"),
    ]
    layout = base_layout(
        420, {"l": 56, "r": 18, "t": 44, "b": 56},
        xaxis=axis("Weeks on the Hot 100 (songs with more than 52 weeks are shown at 52)",
                   range=[0.4, 52.6], tickvals=[1, 5, 10, 15, 20, 25, 30, 35, 40, 45, 52],
                   showgrid=False),
        yaxis=axis("Share of the era's debuts", range=[0, 35], ticksuffix="%", dtick=10),
        showlegend=True,
        legend={"orientation": "h", "x": 0, "y": 1.02, "yanchor": "bottom",
                "font": {"size": 13, "color": INK}, "itemclick": "toggle"},
        annotations=notes, hovermode="closest")
    return {"data": traces, "layout": layout}


def fig3_polarized():
    t = pd.read_csv(SUMMARY / "q1_tier_medians.csv")
    tiers = ["51-100", "11-50", "Top 10"]                 # bottom to top
    rows = {tier: i for i, tier in enumerate(tiers)}
    ticktext = ["Peaked at<br>No. 51–100", "Peaked at<br>No. 11–50", "Peaked in<br>the Top 10"]
    traces, start_x, end_x = [], [], []
    for era, colour in [("1990-2004", OLD), ("2015-2020", NEW)]:
        part = t[t["era"] == era].set_index("peak_tier").loc[tiers]
        x = part["median_weeks"].tolist()
        hollow = era == "1990-2004"
        traces.append({
            "type": "scatter", "mode": "markers", "name": f"{era.replace('-', '–')} debuts",
            "x": x, "y": [rows[tr] for tr in tiers],
            "marker": {"size": 18, "color": SURFACE if hollow else colour,
                       "line": {"color": colour if hollow else SURFACE, "width": 3 if hollow else 2}},
            "error_x": {"type": "data", "symmetric": False,
                        "array": (part["ci_high"] - part["median_weeks"]).tolist(),
                        "arrayminus": (part["median_weeks"] - part["ci_low"]).tolist(),
                        "color": colour, "thickness": 1.5, "width": 6},
            "customdata": part[["ci_low", "ci_high", "songs"]].values.tolist(),
            "hovertemplate": (f"<b>{era.replace('-', '–')} debuts</b><br>"
                              "Median: %{x:.0f} weeks on the chart<br>"
                              "95% interval: %{customdata[0]:.0f} to %{customdata[1]:.0f} weeks<br>"
                              "%{customdata[2]:,} songs<extra></extra>")})
        (start_x if hollow else end_x).extend(x)

    notes = []
    for i, (old, new) in enumerate(zip(start_x, end_x)):
        notes.append({"x": new, "y": i, "ax": old, "ay": i, "xref": "x", "yref": "y",
                      "axref": "x", "ayref": "y", "showarrow": True, "text": "",
                      "arrowhead": 2, "arrowsize": 1.1, "arrowwidth": 2, "arrowcolor": "#d0d0cc",
                      "standoff": 12, "startstandoff": 12, "name": "move"})
        change = new - old
        notes.append({"x": new, "y": i, "yshift": 22, "showarrow": False, "name": "move",
                      "text": f"<b>{new:.0f} wk</b> ({'+' if change > 0 else '−'}{abs(change):.0f})",
                      "font": {"size": 13, "color": INK}})
        notes.append({"x": old, "y": i, "yshift": -24, "showarrow": False,
                      "text": f"{old:.0f} wk", "font": {"size": 12, "color": MUTED}})
    poles = [
        {"type": "rect", "xref": "x", "yref": "paper", "x0": -0.5, "x1": 3.5, "y0": 0, "y1": 1,
         "fillcolor": "#ffffff", "opacity": 0.045, "line": {"width": 0}, "layer": "below"},
        {"type": "rect", "xref": "x", "yref": "paper", "x0": 25.5, "x1": 32, "y0": 0, "y1": 1,
         "fillcolor": "#ffffff", "opacity": 0.045, "line": {"width": 0}, "layer": "below"},
    ]
    notes += [
        {"x": -0.4, "y": 1.0, "xref": "x", "yref": "paper", "xanchor": "left", "yanchor": "bottom",
         "showarrow": False, "text": "Gone in a week", "font": {"size": 12.5, "color": MUTED}},
        {"x": 31.9, "y": 1.0, "xref": "x", "yref": "paper", "xanchor": "right", "yanchor": "bottom",
         "showarrow": False, "text": "Here for half a year", "font": {"size": 12.5, "color": MUTED}},
    ]
    layout = base_layout(
        400, {"l": 96, "r": 18, "t": 64, "b": 56},
        xaxis=axis("Median weeks on the Hot 100", range=[-0.5, 32], dtick=4),
        yaxis=axis(None, range=[-0.6, 2.6], tickvals=[0, 1, 2], ticktext=ticktext,
                   showgrid=False, tickfont={"size": 13, "color": INK}),
        showlegend=True,
        legend={"orientation": "h", "x": 0, "y": 1.13, "yanchor": "bottom",
                "font": {"size": 13, "color": INK}, "itemclick": False, "itemdoubleclick": False},
        annotations=notes, shapes=poles, hovermode="closest")
    # index.html slides the green dots from the old positions to the new ones once,
    # when the chart scrolls into view: the chart pulls apart in front of the reader.
    return {"data": traces, "layout": layout,
            "animate": {"trace": 1, "from": start_x, "to": end_x}}


# --------------------------------------------------------------------------
# Q2  Spotify: one world chart?
# --------------------------------------------------------------------------
MAP_LABELS = {"TR": (39, 35), "NG": (9, 8), "JP": (37, 139), "IN": (22, 79),
              "BR": (-10, -52), "US": (39, -98), "GB": (56, -22)}


def fig4_map():
    t = pd.read_csv(SUMMARY / "q2_country_overlap.csv", keep_default_na=False).set_index("country")
    hover = [f"<b>{r.name}</b><br>Overlap with Global Top 50: {r.overlap_pct:.1f}%"
             f"<br>Songs shared with Global, per week: {r.shared_songs:.1f} of 50"
             f"<br>Most similar country: {COUNTRIES[r.closest_country][1]} ({r.closest_overlap_pct:.0f}%)"
             f"<br>Songs charting only here: {r.local_only_pct:.0f}%"
             for r in t.itertuples()]
    common = {"type": "choropleth", "locationmode": "ISO-3", "locations": t["iso3"].tolist(),
              "text": hover, "hovertemplate": "%{text}<extra></extra>",
              "marker": {"line": {"color": SURFACE, "width": 0.6}}}

    def colorbar(title, suffix):   # a horizontal scale in the empty bottom-left corner of the map
        return {"title": {"text": title, "font": {"size": 12, "color": MUTED}, "side": "top"},
                "ticksuffix": suffix, "orientation": "h", "len": 0.26, "thickness": 10,
                "x": 0.02, "xanchor": "left", "y": 0.06, "yanchor": "bottom", "outlinewidth": 0,
                "tickfont": {"size": 11, "color": MUTED}}

    overlap = dict(common, z=t["overlap_pct"].round(2).tolist(), zmin=0, zmax=45, visible=True,
                   colorscale=[[0, "#163826"], [0.2, "#1b5e36"], [0.45, "#1a9447"],
                               [0.7, "#1ed760"], [1, "#b8f7cd"]],
                   colorbar=colorbar("Overlap with the Global Top 50", "%"))
    local = dict(common, z=t["local_only_pct"].round(2).tolist(), zmin=0, zmax=100, visible=False,
                 colorscale=[[0, "#241a45"], [0.25, "#3f2f86"], [0.5, "#6a55d0"],
                             [0.75, "#a191f7"], [1, "#e4dcff"]],          # one hue (purple), dark to light
                 colorbar=colorbar("Songs that chart only here", "%"))

    def labels(column, digits, visible):
        return {"type": "scattergeo", "mode": "text", "hoverinfo": "skip", "visible": visible,
                "lat": [MAP_LABELS[c][0] for c in MAP_LABELS],
                "lon": [MAP_LABELS[c][1] for c in MAP_LABELS],
                "text": [f"<b>{COUNTRIES[c][1]} {t.loc[c, column]:.{digits}f}%</b>" for c in MAP_LABELS],
                "textfont": {"size": 12, "color": "#ffffff", "family": FONT,
                             "shadow": "0 0 3px #000, 0 0 3px #000, 0 0 6px #000"}}

    layout = base_layout(
        500, {"l": 0, "r": 0, "t": 0, "b": 0},
        geo={"projection": {"type": "natural earth"}, "showframe": False, "showcoastlines": False,
             "showland": True, "landcolor": "#2a2a2a", "showcountries": True,
             "countrycolor": SURFACE, "countrywidth": 0.6, "showocean": False, "showlakes": False,
             "bgcolor": "rgba(0,0,0,0)", "lataxis": {"range": [-58, 84]}},
        dragmode="pan")
    return {"data": [overlap, local, labels("overlap_pct", 1, True), labels("local_only_pct", 0, False)],
            "layout": layout,
            "views": {"overlap": [True, False, True, False], "local": [False, True, False, True]}}


def spark_monthly():
    m = pd.read_csv(SUMMARY / "q2_monthly_overlap.csv")
    first, last = m["overlap_pct"].iloc[:3].mean(), m["overlap_pct"].iloc[-3:].mean()
    line = {"type": "scatter", "mode": "lines+markers", "x": m["week"].tolist(),
            "y": m["overlap_pct"].tolist(), "line": {"color": NEW, "width": 3},
            "marker": {"size": 8, "color": NEW},
            "hovertemplate": "%{x}: %{y:.1f}% average overlap<extra></extra>"}
    shades = [{"type": "rect", "xref": "x", "yref": "paper", "x0": x0, "x1": x1, "y0": 0, "y1": 1,
               "fillcolor": "#ffffff", "opacity": 0.06, "line": {"width": 0}, "layer": "below"}
              for x0, x1 in [(-0.5, 2.5), (len(m) - 3.5, len(m) - 0.5)]]
    notes = [{"x": 1, "y": 1, "yref": "paper", "yanchor": "bottom", "showarrow": False,
              "text": f"first 3 months: {first:.1f}%", "font": {"size": 14, "color": INK}},
             {"x": len(m) - 2, "y": 1, "yref": "paper", "yanchor": "bottom", "showarrow": False,
              "text": f"last 3 months: {last:.1f}%", "font": {"size": 14, "color": INK}}]
    layout = base_layout(
        340, {"l": 48, "r": 12, "t": 32, "b": 36},   # tall enough to read on a projector
        xaxis=axis(None, type="category", tickvals=[m["week"].iloc[i] for i in (0, 6, 12, 18)],
                   showgrid=False),
        yaxis=axis(None, range=[8, 20], ticksuffix="%", dtick=4),
        shapes=shades, annotations=notes, hovermode="closest")
    return {"data": [line], "layout": layout}


# --------------------------------------------------------------------------
# Q3  Old Billboard hits on Spotify today
# --------------------------------------------------------------------------
HOVER_SONG = ("<b>%{customdata[0]}</b><br>%{customdata[1]}<br>"
              "First Hot 100 entry: %{customdata[2]} (peak No. %{customdata[3]})<br>"
              "Weeks on the Hot 100: %{customdata[4]}<br>"
              "Spotify national charts, 2023–25: %{customdata[5]}<extra></extra>")
SONG_COLS = ["song", "artist", "debut_year", "peak", "total_weeks", "spotify_countries"]


def fig5_scatter():
    m = pd.read_csv(SUMMARY / "q3_billboard_spotify_matches.csv")
    traces = []
    for is_xmas, colour, name, size in [(False, OTHER, "Other songs", 8), (True, XMAS, "Christmas songs", 15)]:
        part = m[m["holiday"] == is_xmas]
        # Many songs share the same whole-number values, so the points are spread
        # by up to 5% (multiplied, because both axes use a log scale).
        x = (part["total_weeks"] * np.exp(RNG.uniform(-0.05, 0.05, len(part)))).round(3).tolist()
        y = (part["spotify_countries"] * np.exp(RNG.uniform(-0.05, 0.05, len(part)))).round(3).tolist()
        group = "xmas" if is_xmas else "other"
        if is_xmas:   # a soft glow under each Christmas dot: fairy lights on a winter night
            traces.append({"type": "scatter", "mode": "markers", "x": x, "y": y, "legendgroup": group,
                           "showlegend": False, "hoverinfo": "skip",
                           "marker": {"size": 30, "color": "rgba(222,143,5,0.20)", "line": {"width": 0}}})
        traces.append({
            "type": "scatter", "mode": "markers", "name": f"{name} ({len(part)})", "legendgroup": group,
            "uid": "mint" if is_xmas else "other",      # the page paints "mint" points as peppermints
            "x": x, "y": y, "customdata": part[SONG_COLS].values.tolist(), "hovertemplate": HOVER_SONG,
            "marker": {"size": size, "color": colour, "opacity": 1 if is_xmas else 0.6,
                       "line": {"color": XMAS if is_xmas else "#0b1322", "width": 1.5}}})
    log = math.log10
    wide = m[m["spotify_countries"] >= 40]
    # Note: on a log axis, plotly.js 4 places shapes in data units but annotations in log10 units.
    band = [{"type": "rect", "xref": "paper", "yref": "y", "x0": 0, "x1": 1,
             "y0": 38, "y1": 78, "fillcolor": "#ffffff", "opacity": 0.05,
             "line": {"width": 0}, "layer": "below"}]

    def song_note(title, text, ax, ay, **extra):
        r = m[m["song"] == title].iloc[0]
        return note(log(r["total_weeks"]), log(r["spotify_countries"]), text, ax=ax, ay=ay, **extra)

    notes = [
        {"x": 0.01, "y": log(76), "xref": "paper", "yref": "y", "xanchor": "left", "yanchor": "top",
         "showarrow": False, "align": "left", "font": {"size": 12.5, "color": INK},
         "text": f"<b>40+ countries: {len(wide)} songs</b>, {int(wide['holiday'].sum())} of them Christmas songs"},
        song_note("Blinding Lights", "Blinding Lights<br>90 weeks · 15 countries", -20, 52, xanchor="right"),
    ]
    layout = base_layout(
        520, {"l": 64, "r": 18, "t": 40, "b": 64},
        xaxis=axis("Weeks it spent on the Billboard Hot 100 (log scale)", type="log",
                   range=[log(0.8), log(115)], tickvals=[1, 2, 5, 10, 20, 50, 90],
                   gridcolor="#1f2c42"),
        yaxis=axis("Countries whose Spotify Top 50 it reached, 2023–25 (log scale)", type="log",
                   range=[log(0.8), log(80)], tickvals=[1, 2, 5, 10, 20, 40, 63], gridcolor="#1f2c42"),
        showlegend=True,
        legend={"orientation": "h", "x": 0, "y": 1.02, "yanchor": "bottom",
                "font": {"size": 13.5, "color": INK}, "itemsizing": "constant",
                "itemclick": "toggle", "itemdoubleclick": "toggleothers"},
        shapes=band, annotations=notes, hovermode="closest", hoverdistance=12)
    return {"data": traces, "layout": layout}


def fig6_tree():
    m = pd.read_csv(SUMMARY / "q3_billboard_spotify_matches.csv")
    wide = (m[m["spotify_countries"] >= 40]
            .sort_values(["spotify_countries", "total_weeks"], ascending=[False, False])
            .reset_index(drop=True))
    wide["row"] = range(len(wide))              # row 0 = widest branch, at the bottom
    traces = []
    for is_xmas, colour, text_colour, name, bulb in [(True, PINE, "#ffffff", "Christmas songs", CANDY),
                                                     (False, FROST, "#0d1626", "Other songs", OTHER)]:
        # (Christmas ornaments are drawn as red-and-white peppermints by the page, pattern #mint-red)
        part = wide[wide["holiday"] == is_xmas]
        group = "xmas" if is_xmas else "other"
        # A branch is a bar centred on zero: its full width is the number of countries.
        traces.append({
            "type": "bar", "orientation": "h", "name": f"{name} ({len(part)})", "legendgroup": group,
            "y": part["row"].tolist(), "x": part["spotify_countries"].tolist(),
            "base": (-part["spotify_countries"] / 2).tolist(), "width": 0.8,
            "marker": {"color": colour, "line": {"width": 0}, "cornerradius": 4},
            "text": [f"{s} · {c}" for s, c in zip(part["song"], part["spotify_countries"])],
            "textposition": "inside", "insidetextanchor": "middle",
            "textfont": {"color": text_colour, "size": 12.5, "family": FONT},
            "customdata": part[SONG_COLS].values.tolist(), "hovertemplate": HOVER_SONG})
        half = (part["spotify_countries"] / 2).tolist()
        traces.append({   # an ornament at both tips of every branch
            "type": "scatter", "mode": "markers", "legendgroup": group, "showlegend": False,
            "uid": "mint-red" if is_xmas else "bulb",
            "x": [-h for h in half] + half, "y": part["row"].tolist() * 2, "hoverinfo": "skip",
            "marker": {"size": 15 if is_xmas else 11, "color": bulb,
                       "line": {"color": CANDY if is_xmas else "#0b1322", "width": 1.5}}})
    top = len(wide)
    traces.append({"type": "scatter", "mode": "markers", "x": [0], "y": [top - 0.15],
                   "hoverinfo": "skip", "showlegend": False,
                   "marker": {"symbol": "star", "size": 30, "color": "#ffd166",
                              "line": {"color": "#0b1322", "width": 1}}})
    trunk = [{"type": "rect", "xref": "x", "yref": "y", "x0": -2.6, "x1": 2.6, "y0": -1.15, "y1": -0.45,
              "fillcolor": "#6b4a2b", "line": {"width": 0}, "layer": "below"},
             {"type": "line", "xref": "paper", "yref": "y", "x0": 0.1, "x1": 0.9, "y0": -1.15, "y1": -1.15,
              "line": {"color": "#dfe8f2", "width": 2}}]
    layout = base_layout(
        600, {"l": 8, "r": 8, "t": 40, "b": 16},
        xaxis=axis(None, range=[-35, 35], showgrid=False, showticklabels=False, showline=False),
        yaxis=axis(None, range=[-1.4, top + 0.7], showgrid=False, showticklabels=False, showline=False),
        barmode="overlay", bargap=0.15, showlegend=True,
        legend={"orientation": "h", "x": 0.5, "xanchor": "center", "y": 1.0, "yanchor": "bottom",
                "font": {"size": 13.5, "color": INK}, "itemclick": "toggle",
                "itemdoubleclick": "toggleothers"},
        shapes=trunk, hovermode="closest", uniformtext={"minsize": 10, "mode": "show"})
    return {"data": traces, "layout": layout}


def main():
    figs = {"fig1": fig1_trend(), "fig2": fig2_distribution(), "fig3": fig3_polarized(),
            "fig4": fig4_map(), "spark": spark_monthly(), "fig5": fig5_scatter(), "fig6": fig6_tree()}
    js = ("// Made by scripts/site_charts.py from the tables in data/. Do not edit by hand.\n"
          f"window.BYTEME_FIGS = {json.dumps(figs, ensure_ascii=False, separators=(',', ':'))};\n")
    (VISUALS / "site_charts.js").write_text(js, encoding="utf-8")
    print(f"saved visuals/site_charts.js ({len(js) / 1024:.0f} KB, {len(figs)} charts)")
    # The same charts as standalone HTML files in visuals/, so every figure on the site also
    # exists as its own interactive HTML file (open one in a browser; needs internet for plotly.js).
    for key, name in HTML_FILES.items():
        page = HTML_PAGE.format(title=name.replace("_", " ")[:-5],
                                fig=json.dumps(figs[key], ensure_ascii=False, separators=(",", ":")))
        (VISUALS / name).write_text(page, encoding="utf-8")
    print(f"saved {len(HTML_FILES)} standalone HTML charts in visuals/")


HTML_FILES = {"fig1": "fig1_lifespan_trend.html", "fig2": "fig2_lifespan_distribution.html",
              "fig3": "fig3_tier_comparison.html", "fig4": "fig4_overlap_map.html",
              "spark": "q2_monthly_overlap.html", "fig5": "fig5_old_hits_scatter.html",
              "fig6": "fig6_christmas_tree.html"}
HTML_PAGE = """<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title} · byte-me</title>
<script src="https://cdn.jsdelivr.net/npm/plotly.js-dist-min@4.1.1/plotly.min.js"></script>
<style>body {{ margin: 0; padding: 24px; background: #121212; }}</style></head>
<body><div id="chart"></div>
<script>
var fig = {fig};
Plotly.newPlot("chart", fig.data, fig.layout, {{responsive: true, displaylogo: false, topojsonURL: "topojson/"}});
</script></body></html>
"""


if __name__ == "__main__":
    main()
