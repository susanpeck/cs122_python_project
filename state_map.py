"""
State comparison map for the BRFSS State Health Explorer

Filters the cleaned BRFSS data for one health measure, one survey response and
one group across every year, then builds an interactive US map with a year
slider. Plotly writes the map's HTML and JavaScript. No Flask code lives here, so every function can be tested in a
notebook first
"""

import re

import pandas as pd
import plotly.express as px

from analysis import CDC_CALCULATED_NOTE, GROUP_DESCRIPTIONS, RESPONSE_PHRASES, question_for
from data_cleaner import STATE_ABBREVIATIONS


# Light to dark blue, one color only, so a darker state always means a higher percent
MAP_COLOR_SCALE = ["#cde2fb", "#9ec5f4", "#6da7ec", "#3987e5", "#256abf", "#184f95", "#0d366b"]

# Footnote drawn inside the map, so a downloaded map keeps the source
MAP_FOOTNOTE = (
    "Percents are weighted to each state's adult population and are not age-adjusted. "
    "States left blank have no estimate for that year.<br>"
    "Source: CDC Behavioral Risk Factor Surveillance System (BRFSS), data.cdc.gov"
)

# Columns of the standard state table
STATE_COLUMNS = ["year", "state_code", "state", "estimate", "lower", "upper"]


def filter_state_view(data, label, answer, group, start_year, end_year):
    """
    Build the state table: one row per state and year for one measure, response and group

    Parameters
    ----------
    data : pandas.DataFrame
        Cleaned BRFSS data
    label : str
        Short label of the health measure
    answer : str
        Survey response to map, for example "Yes"
    group : str
        One group, for example "Female" or "Overall"
    start_year, end_year : int
        First and last year, both included

    Returns
    -------
    pandas.DataFrame
        Columns year, state_code, state, estimate, lower, upper, rank and
        ranked_states, sorted by year and state name. Rank 1 is the highest
        percent that year, and ranked_states counts the states with an estimate
    """
    question = question_for(label)
    # each comparison gives True or False per row, & keeps rows where every condition is True
    rows = data[
        (data["question"] == question)
        & (data["response"] == answer)
        & (data["break_out"] == group)
        & (data["year"].between(start_year, end_year))
        & (data["locationabbr"].isin(STATE_ABBREVIATIONS))
    ]
    table = rows.rename(
        columns={
            "locationabbr": "state_code",
            "locationdesc": "state",
            "data_value": "estimate",
            "confidence_limit_low": "lower",
            "confidence_limit_high": "upper",
        }
    )[STATE_COLUMNS].copy()
    table["year"] = table["year"].astype(int)
    # rank within each year, ascending=False gives rank 1 to the highest percent, "min" gives ties the same rank
    table["rank"] = table.groupby("year")["estimate"].rank(ascending=False, method="min")
    # transform("count") gives every row the number of states with an estimate in that year
    table["ranked_states"] = table.groupby("year")["estimate"].transform("count")
    return table.sort_values(["year", "state"]).reset_index(drop=True)


def states_without_data(table, state_names, start_year, end_year):
    """
    List the states with no estimate in each year

    A state counts as missing when the year has no row for the state, or the
    row's estimate is empty because CDC withheld it

    Parameters
    ----------
    table : pandas.DataFrame
        Result of filter_state_view
    state_names : list of str
        Every state name that should appear, usually the 50 states and DC
    start_year, end_year : int
        First and last year, both included

    Returns
    -------
    dict
        Year mapped to an alphabetical list of state names, only for years
        missing at least one state
    """
    missing = {}
    with_estimate = table.dropna(subset=["estimate"])
    for year in range(start_year, end_year + 1):
        present = set(with_estimate.loc[with_estimate["year"] == year, "state"])
        absent = sorted(set(state_names) - present)
        if absent:
            missing[year] = absent
    return missing


def make_map_title(label, answer, group, start_year, end_year):
    """
    Build the map title and subtitle in the same style as the trend plots

    For example "Percent of Female Adults Ever Diagnosed with Depression by State, 2011 to 2025"

    Parameters
    ----------
    label : str
        Short label of the health measure
    answer : str
        Survey response mapped
    group : str
        Group mapped, for example "Female"
    start_year, end_year : int
        First and last year on the slider

    Returns
    -------
    tuple of str
        Title and subtitle. The subtitle quotes the survey question
    """
    who = GROUP_DESCRIPTIONS.get(group, f"{group} Adults")
    years = f"{start_year} to {end_year}"
    phrase = RESPONSE_PHRASES.get(label, {}).get(answer)
    if phrase:
        title = f"Percent of {who} {phrase} by State, {years}"
    else:
        title = f"Percent of {who} Answering '{answer}': {label} by State, {years}"
    question = question_for(label).replace(CDC_CALCULATED_NOTE, "")
    subtitle = f"Survey question: {question}"
    return title, subtitle


def state_wide_table(table, state_names):
    """
    Reshape the state table to one row per state and one column per year

    Parameters
    ----------
    table : pandas.DataFrame
        Result of filter_state_view
    state_names : list of str
        Every state name that should appear as a row, even with no data

    Returns
    -------
    pandas.DataFrame
        Index named State in alphabetical order, one column per year holding
        the percent rounded to 1 decimal, NaN where no estimate exists
    """
    wide = table.pivot(index="state", columns="year", values="estimate").round(1)
    # reindex adds a row of NaN for any state with no rows at all
    wide = wide.reindex(sorted(state_names))
    wide.index.name = "State"
    wide.columns.name = None
    return wide


def state_csv_table(table):
    """
    Arrange the state table for the CSV download, one row per state and year

    Parameters
    ----------
    table : pandas.DataFrame
        Result of filter_state_view

    Returns
    -------
    pandas.DataFrame
        Columns State, State code, Year, Percent (%), 95% CI lower (%),
        95% CI upper (%) and Rank (1 = highest), sorted by state then year
    """
    out = table.sort_values(["state", "year"]).rename(
        columns={
            "state": "State",
            "state_code": "State code",
            "year": "Year",
            "estimate": "Percent (%)",
            "lower": "95% CI lower (%)",
            "upper": "95% CI upper (%)",
            "rank": "Rank (1 = highest)",
        }
    )
    # Int64 with a capital I is the pandas whole-number type that allows empty values
    out["Rank (1 = highest)"] = out["Rank (1 = highest)"].astype("Int64")
    return out[["State", "State code", "Year", "Percent (%)", "95% CI lower (%)", "95% CI upper (%)", "Rank (1 = highest)"]]


def make_file_stem(label, answer, group, start_year, end_year):
    """
    Build a descriptive file name, without extension, for the map and table downloads

    For example "depression-yes_female_by-state_2011-2025"

    Parameters
    ----------
    label : str
        Short label of the health measure
    answer : str
        Survey response mapped
    group : str
        Group mapped
    start_year, end_year : int
        First and last year

    Returns
    -------
    str
        Lowercase name made of letters, digits, dashes and underscores only
    """
    def slug(text):
        # re.sub swaps every run of characters other than letters and digits for one dash
        return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")

    return f"{slug(label)}-{slug(answer)}_{slug(group)}_by-state_{start_year}-{end_year}"


def build_state_map(table, title, subtitle, file_stem="state-map", topojson_url=None):
    """
    Build the interactive US map with a year slider and Play button

    Every year becomes one frame of the animation, so dragging the slider
    changes the map in the browser without reloading the page. The color range
    is fixed across all years, so a darker state in a later year really is
    higher. States with no estimate in a year are left blank in that frame

    Parameters
    ----------
    table : pandas.DataFrame
        Result of filter_state_view
    title : str
        Map title, usually the first value returned by make_map_title
    subtitle : str
        Smaller line under the title
    file_stem : str, default "state-map"
        Name used when the map is saved with the camera button in the map toolbar
    topojson_url : str, optional
        Folder address holding usa_110m.json, the state outlines. Plotly
        otherwise downloads the outlines from the internet each time the page opens

    Returns
    -------
    str
        HTML for the map, without the Plotly JavaScript library, which the page
        loads separately

    Raises
    ------
    ValueError
        If the table has no estimates to map
    """
    shown = table.dropna(subset=["estimate"]).copy()
    if shown.empty:
        raise ValueError("No data available for these choices")

    # one color range for every year, from the lowest to the highest state across all years
    low = float(shown["estimate"].min())
    high = float(shown["estimate"].max())
    # the rank as whole numbers, ready for the hover box
    shown["rank"] = shown["rank"].astype(int)
    shown["ranked_states"] = shown["ranked_states"].astype(int)

    fig = px.choropleth(
        shown,
        locations="state_code",
        locationmode="USA-states",
        color="estimate",
        scope="usa",
        animation_frame="year",
        range_color=(low, high),
        color_continuous_scale=MAP_COLOR_SCALE,
        custom_data=["state", "year", "estimate", "lower", "upper", "rank", "ranked_states"],
    )

    # hover text, %{customdata[2]:.1f} shows the third custom_data column with 1 decimal
    hover = (
        "<b>%{customdata[0]}, %{customdata[1]}</b><br>"
        "Percent: %{customdata[2]:.1f}%<br>"
        "95% CI: %{customdata[3]:.1f} to %{customdata[4]:.1f}<br>"
        "Rank %{customdata[5]} of %{customdata[6]} (1 = highest)"
        "<extra></extra>"
    )
    # the first year's map and every slider frame each carry a copy of the hover text
    fig.update_traces(hovertemplate=hover, marker_line_color="white", marker_line_width=0.6)
    for frame in fig.frames:
        for trace in frame.data:
            trace.hovertemplate = hover
            trace.marker.line.color = "white"
            trace.marker.line.width = 0.6

    text_color = "#24323d"
    muted_color = "#60717e"
    fig.update_layout(
        title={
            "text": title,
            # subtitle sits on a separate smaller gray line under the title
            "subtitle": {"text": subtitle, "font": {"size": 13, "color": muted_color}},
            "x": 0.01,
            "xanchor": "left",
            "font": {"size": 18, "color": text_color},
        },
        font={"family": "Arial, sans-serif", "color": text_color},
        coloraxis_colorbar={"title": {"text": "Percent of<br>adults (%)"}, "ticksuffix": "%"},
        margin={"l": 10, "r": 10, "t": 90, "b": 90},
        height=620,
        # white land with gray state borders, so a state with no estimate shows as an empty outline
        geo={
            "bgcolor": "white",
            "showland": True,
            "landcolor": "white",
            "showlakes": False,
            "showsubunits": True,
            "subunitcolor": "#9aa5ad",
            "subunitwidth": 0.6,
        },
        paper_bgcolor="white",
    )
    fig.add_annotation(
        text=MAP_FOOTNOTE,
        x=0,
        y=-0.02,
        xref="paper",
        yref="paper",
        xanchor="left",
        yanchor="top",
        showarrow=False,
        align="left",
        font={"size": 11, "color": muted_color},
    )

    # the slider label reads "Year: 2011" instead of plotly's default "year=2011"
    if fig.layout.sliders:
        fig.layout.sliders[0].currentvalue = {"prefix": "Year: ", "font": {"size": 14}}
        fig.layout.sliders[0].pad = {"t": 60}
    if fig.layout.updatemenus:
        fig.layout.updatemenus[0].pad = {"t": 70, "r": 10}

    config = {
        "displaylogo": False,
        # the camera button saves a PNG with the descriptive name at twice the screen resolution
        "toImageButtonOptions": {"format": "png", "filename": file_stem, "scale": 2},
    }
    if topojson_url:
        # topojsonURL tells the map where to find the state outline file
        config["topojsonURL"] = topojson_url
    # auto_play=False keeps the map on the first year until the user drags the slider or presses Play
    return fig.to_html(full_html=False, include_plotlyjs=False, config=config, auto_play=False)