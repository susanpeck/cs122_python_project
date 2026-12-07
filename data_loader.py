"""
Download BRFSS data from the CDC and keep the local CSV files up to date

The CDC publishes BRFSS prevalence data on its Socrata open data portal
(dataset dttw-5yxu). This file requests only the rows for one measure, a year
range and an optional population group, saves each raw download in
data/raw, and merges the cleaned rows into the shared file
data/cleaned/brfss_cleaned.csv. No Flask code lives here, so the functions can
be tested on their own.
"""

# json writes the small summary file describing the last refresh
import json

# os reads the optional SOCRATA_APP_TOKEN environment variable
import os

# time pauses between retries when the CDC server is busy
import time

# datetime gives the time stamp used in each raw file name
from datetime import datetime, timezone

# stores files or locations as an object
from pathlib import Path

# pandas handles data
import pandas as pd

# requests sends the web requests to the CDC API
import requests

# the approved measures, groups, states and year range all come from data_cleaner.py,
# so every file in the app uses the same list
from data_cleaner import (
    ALLOWED_GROUPS,
    APPROVED_QUESTIONS,
    MAX_YEAR,
    MIN_YEAR,
    STATE_ABBREVIATIONS,
    clean_brfss_data,
)


# web address of the BRFSS Prevalence Data (2011 to present) JSON endpoint
API_URL = "https://data.cdc.gov/resource/dttw-5yxu.json"
# rows requested per page, Socrata returns at most this many rows per request
PAGE_SIZE = 50000
# safety limit, a single refresh larger than this is stopped and the user asked to narrow it
MAX_ROWS = 250000
# server answers that mean "try again later": too many requests, or a temporary server error
RETRYABLE_STATUS_CODES = {429, 500, 502, 503, 504}
# seconds to wait for the CDC server before giving up on one request
REQUEST_TIMEOUT = 45


def load_cleaned_data(path: Path) -> pd.DataFrame:
    """
    Load the local cleaned file, or return an empty table if it is absent

    Parameters
    ----------
    path : pathlib.Path
        Location of the cleaned CSV file, usually data/cleaned/brfss_cleaned.csv

    Returns
    -------
    pandas.DataFrame
        The cleaned rows, or an empty table when no file has been saved yet,
        for example right after a fresh clone
    """
    if not path.exists():
        return pd.DataFrame()
    return clean_brfss_data(pd.read_csv(path))


def download_brfss_data(
    indicator: str | None,
    start_year: int,
    end_year: int,
    group_category: str | None = None,
    group_value: str | None = None,
) -> pd.DataFrame:
    """
    Download a filtered BRFSS result using paginated Socrata requests

    Checks every choice against the approved lists first, then builds one
    filter (a SoQL "where" clause) so the CDC server returns only the rows
    the app needs. Rows arrive in pages of PAGE_SIZE, and a busy server
    is retried up to three times per page

    Parameters
    ----------
    indicator : str
        Full question text of one approved health measure
    start_year, end_year : int
        First and last survey year, both included
    group_category : str, optional
        One population group category, for example "Sex". None keeps every category
    group_value : str, optional
        One population group, for example "Female". None keeps every group

    Returns
    -------
    pandas.DataFrame
        The downloaded rows as the CDC sent them, before cleaning

    Raises
    ------
    ValueError
        When a choice is outside the approved scope, or the request would
        return more than MAX_ROWS rows
    requests.RequestException
        When the CDC server cannot be reached after three tries
    """
    # check the choices before contacting the CDC
    if indicator not in APPROVED_QUESTIONS:
        raise ValueError("Refresh requires one approved health measure.")
    if not MIN_YEAR <= start_year <= MAX_YEAR or not MIN_YEAR <= end_year <= MAX_YEAR:
        raise ValueError(f"Years must be between {MIN_YEAR} and {MAX_YEAR}.")
    if start_year > end_year:
        raise ValueError("Start year cannot be later than end year.")
    if group_category and group_category not in ALLOWED_GROUPS:
        raise ValueError("Population group category is outside the approved scope.")
    if group_value:
        # every group from every category, joined into one set
        allowed_values = set().union(*ALLOWED_GROUPS.values())
        if group_value not in allowed_values:
            raise ValueError("Population group is outside the approved scope.")
        if group_category and group_value not in ALLOWED_GROUPS[group_category]:
            raise ValueError("Population group does not match its category.")

    # filter conditions sent to the server, joined with AND below
    # only the 50 states and DC, and only the 16 population groups the app uses
    state_values = ", ".join(f"'{state}'" for state in sorted(STATE_ABBREVIATIONS))
    conditions = [
        f"year between {start_year} and {end_year}",
        f"locationabbr in ({state_values})",
        "((break_out_category = 'Overall' AND break_out = 'Overall') "
        "OR (break_out_category = 'Sex' AND break_out in ('Female', 'Male')) "
        "OR (break_out_category = 'Age Group' AND break_out in ('18-24', '25-34', '35-44', '45-54', '55-64', '65+')) "
        "OR (break_out_category = 'Education Attained' AND break_out in ('College graduate', 'H.S. or G.E.D.', 'Less than H.S.', 'Some post-H.S.')) "
        "OR (break_out_category = 'Race/Ethnicity' AND break_out in ('White, non-Hispanic', 'Black, non-Hispanic', 'Hispanic')))"
    ]
    # a single quote inside text is written twice, so it cannot end the quoted text early
    escaped_indicator = indicator.replace("'", "''")
    conditions.append(f"question = '{escaped_indicator}'")
    if group_category:
        escaped_category = group_category.replace("'", "''")
        conditions.append(f"break_out_category = '{escaped_category}'")
    if group_value:
        escaped_value = group_value.replace("'", "''")
        conditions.append(f"break_out = '{escaped_value}'")

    # $select keeps only the columns the app uses, $order keeps paging stable between requests
    params = {
        "$select": (
            "year,locationabbr,locationdesc,class,topic,question,response,"
            "break_out,break_out_category,sample_size,data_value,"
            "confidence_limit_low,confidence_limit_high,data_value_unit"
        ),
        "$where": " AND ".join(conditions),
        "$order": "year,locationabbr,question",
    }

    rows = []
    offset = 0
    # an app token is optional, it raises the CDC's rate limit when set
    app_token = os.getenv("SOCRATA_APP_TOKEN")
    headers = {"User-Agent": "CS122 BRFSS State Health Explorer/1.0"}
    if app_token:
        headers["X-App-Token"] = app_token

    # request one page at a time until a page comes back short or empty
    while True:
        # | joins two dicts, adding this page's size and starting row
        page_params = params | {"$limit": PAGE_SIZE, "$offset": offset}
        response = None
        # up to three tries per page
        for attempt in range(3):
            try:
                response = requests.get(
                    API_URL,
                    params=page_params,
                    headers=headers,
                    timeout=REQUEST_TIMEOUT,
                )
            except requests.RequestException:
                # no connection or a timeout: give up on the third try, otherwise wait 1 then 2 seconds
                if attempt == 2:
                    raise
                time.sleep(2 ** attempt)
                continue
            if response.status_code not in RETRYABLE_STATUS_CODES:
                break
            if attempt < 2:
                # the server may say how long to wait, capped at 30 seconds
                retry_after = response.headers.get("Retry-After")
                try:
                    delay = min(float(retry_after), 30) if retry_after else 2 ** attempt
                except ValueError:
                    delay = 2 ** attempt
                time.sleep(delay)

        if response is None:
            raise RuntimeError("The CDC request did not return a response.")
        # stops here with an error message for any failed answer, such as 404 or a final 503
        response.raise_for_status()
        page = response.json()

        if not page:
            break

        if len(rows) + len(page) > MAX_ROWS:
            raise ValueError(
                f"The filtered request exceeded the safety limit of {MAX_ROWS:,} rows. "
                "Choose one measure, fewer years, or one population group."
            )

        rows.extend(page)
        offset += len(page)

        # a page shorter than PAGE_SIZE is the last one
        if len(page) < PAGE_SIZE:
            break

    return pd.DataFrame(rows)


def refresh_brfss_data(
    raw_dir: Path,
    cleaned_file: Path,
    indicator: str | None,
    start_year: int,
    end_year: int,
    group_category: str | None = None,
    group_value: str | None = None,
) -> pd.DataFrame:
    """
    Download, validate, and atomically merge rows into the shared cleaned file

    Saved rows for the same measure, years and group are replaced by the new
    download, and every other measure already saved is kept. Both files are
    written to temporary names first and then renamed, so a failure part way
    through leaves the existing cleaned file unchanged

    Parameters
    ----------
    raw_dir : pathlib.Path
        Folder for the raw downloads, usually data/raw
    cleaned_file : pathlib.Path
        The shared cleaned CSV, usually data/cleaned/brfss_cleaned.csv
    indicator : str
        Full question text of one approved health measure
    start_year, end_year : int
        First and last survey year, both included
    group_category : str, optional
        One population group category, or None for every category
    group_value : str, optional
        One population group, or None for every group

    Returns
    -------
    pandas.DataFrame
        The cleaned rows from this download only

    Raises
    ------
    ValueError
        When the download has no usable rows after cleaning, or a choice is
        outside the approved scope
    """
    raw_dir.mkdir(parents=True, exist_ok=True)
    cleaned_file.parent.mkdir(parents=True, exist_ok=True)

    data = download_brfss_data(
        indicator,
        start_year,
        end_year,
        group_category=group_category,
        group_value=group_value,
    )
    cleaned = clean_brfss_data(data)

    # stop before writing anything, so an empty download cannot wipe out saved data
    if cleaned.empty:
        raise ValueError("The request returned no usable rows.")

    # each raw download gets its own time-stamped file, the files are never overwritten
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    raw_file = raw_dir / f"brfss_raw_{timestamp}.csv"
    raw_temp = raw_file.with_suffix(".tmp.csv")
    cleaned_temp = cleaned_file.with_suffix(".tmp.csv")

    existing = load_cleaned_data(cleaned_file)
    if existing.empty:
        merged = cleaned
    else:
        existing = clean_brfss_data(existing)
        # True for saved rows covered by this download, which are dropped and replaced
        replace_mask = existing["question"].eq(indicator) & existing["year"].between(start_year, end_year)
        if group_category:
            replace_mask &= existing["break_out_category"].eq(group_category)
        if group_value:
            replace_mask &= existing["break_out"].eq(group_value)
        # ~ flips True and False, so this keeps every saved row the download does not cover
        merged = pd.concat([existing.loc[~replace_mask], cleaned], ignore_index=True)
        merged = merged.drop_duplicates().sort_values(["question", "locationdesc", "year"]).reset_index(drop=True)

    # write to temporary files, then rename, so the real files are never half written
    data.to_csv(raw_temp, index=False)
    merged.to_csv(cleaned_temp, index=False)
    raw_temp.replace(raw_file)
    cleaned_temp.replace(cleaned_file)

    # small summary of this refresh, saved as data/metadata/last_refresh.json
    metadata_dir = raw_dir.parent / "metadata"
    metadata_dir.mkdir(parents=True, exist_ok=True)
    manifest = {
        "refreshed_at_utc": datetime.now(timezone.utc).isoformat(),
        "api_url": API_URL,
        "indicator": indicator,
        "start_year": start_year,
        "end_year": end_year,
        "group_category": group_category,
        "group_value": group_value,
        "rows_downloaded": int(len(data)),
        "rows_saved": int(len(merged)),
        "rows_refreshed": int(len(cleaned)),
        "page_size": PAGE_SIZE,
    }
    (metadata_dir / "last_refresh.json").write_text(json.dumps(manifest, indent=2))
    return cleaned
