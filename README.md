# BRFSS State Health Explorer
This project was created for SJSU Advanced Python Course CS122.

## Authors
- Susan Peck, GitHub: [susanpeck](https://github.com/susanpeck)
- Kanishka Yadav, GitHub: [kanishkay](https://github.com/kanishkay)

## Project Description
This project is a Python application that retrieves state-level health survey estimates from the CDC's Behavioral Risk Factor Surveillance System (BRFSS) and lets users explore them interactively. The app downloads BRFSS prevalence data from 2011 onward from the CDC's open data portal and stores the selected indicators locally as CSV files. Users choose a health indicator, a state, and a range of years through a web interface. The app then analyzes how prevalence has changed over time and, where the data allow, how results for women compare with results for men. Results are displayed through interactive visualizations, including time-series plots and comparisons between states. Where available, 95% confidence intervals are shown to help users understand the uncertainty associated with survey estimates.

### Screenshots
**Data Explorer**
![Data Explorer page](docs/data_explorer.png)

**Trends Over Time**
![Trends Over Time page](docs/trends_over_time.png)

**Compare States**
![Compare States page](docs/compare_states.png)

## Project Outline/Plan

### Interface Plan
The interface is a web application built with Flask and run locally in a web browser. The final app has three pages linked from the navigation bar.

- **Data Explorer:** choose a health measure, a year range and an optional population group, download or refresh the data from the CDC, and preview the stored table.
  - Widgets: measure dropdown, start year and end year inputs, group category and group dropdowns, Refresh CDC data and Load existing local data buttons, preview filters, data preview table, status message.
- **Trends Over Time:** choose a measure, a state and a year range, then compare population groups (for example women versus men) or compare the survey responses of one group. Shows a trend plot with optional 95% confidence bands, a table of the numbers, and notes on years with no data.
  - Widgets: measure, state, survey response, group category and group dropdowns, compare survey responses checkbox, start year and end year inputs, confidence band checkbox, Download plot (PNG) and Download table (CSV) buttons.
- **Compare States:** choose a measure, survey response and group to see an interactive US map colored by percent, with a year slider and Play button. Hovering over a state shows its percent, 95% confidence interval and rank. A table lists every state and year.
  - Widgets: measure, survey response and group dropdowns, year slider, camera button to save the map, Download table (CSV) button.

### Data Collection and Storage Plan
- **Source:** the CDC's BRFSS Prevalence Data (2011 to present), dataset ID dttw-5yxu, on data.cdc.gov.
- **Method:** the app requests JSON from the portal's Socrata API (`https://data.cdc.gov/resource/dttw-5yxu.json`), with filters in the request for the chosen measure, years and optional group, and reads it into a pandas table. Requests are paginated 50,000 rows at a time.
- **Cleaning:** keep only state-level rows (any national or other non-state rows are removed), convert the estimate and confidence limit columns to numbers, and keep one row per state, year, indicator, and group.
- **Storage:** the application keeps one shared cleaned CSV at `data/cleaned/brfss_cleaned.csv`. A refresh replaces only the selected measure, year range, and optional population-group slice, preserving other measures already stored. Each raw API response is saved separately in `data/raw/`.
- **Refresh:** the refresh button makes a filtered, paginated API request and merges the result into the shared cleaned file. If the download or validation fails, the existing cleaned CSV is preserved and the app shows a status message.

### Data Analysis and Visualization Plan
This section is the original plan. The trend line fit and significance test were not built; the final app plots the estimates and their 95% confidence limits directly. See Features for what the app does.

Analysis (planned):
- **Trend over time:** for the chosen state and indicator, fit a straight line to prevalence across years and test whether the slope differs from zero, using numpy and scipy. If standard errors can be recovered from the confidence limits, weight years by their precision. Otherwise use an unweighted fit.
- **Women versus men:** where the data include a sex breakout, take the difference between the two prevalence estimates in each year, along with its standard error, treating the two estimates as independent (an approximation). Flag a difference when its interval excludes zero. Also examine whether the gap changes over time.
- **Uncertainty:** carry the confidence limits from the data, where available, through to the plots.
- **Interpretation:** the data are state-level summaries, so any association is a pattern across states and cannot be read as an effect on individuals.

Visualization (planned, using matplotlib):
- A time series for the selected state and indicator with an uncertainty band, showing women and men together where possible.
- A comparison of states for a selected year, with intervals.
- Plots can be exported from the interface.

## Features
- Download BRFSS state-level prevalence data for 23 health measures from the CDC and store it locally, so the app works offline after the first download
- Preview and filter the stored data by measure, state, years and population group
- Trend over time plots for one state, comparing groups (sex, age, education, race/ethnicity) or survey responses, with optional 95% confidence bands
- Interactive US map comparing all 50 states and DC for one measure, with a year slider, hover details and state ranks
- Notes for each measure, and messages for years or states the CDC withheld
- Download plots as PNG and tables as CSV with descriptive file names

## Data sources
| Website | What is pulled | Method (API, scraping, or download) |
|---------|----------------|-------------------------------------|
| [data.cdc.gov](https://data.cdc.gov): BRFSS Prevalence Data (2011 to present), dataset ID dttw-5yxu | State-level prevalence estimates by year and health indicator | API request (Socrata JSON endpoint) from the open data portal |

Only 2011 and later data are used. CDC documentation for the 2011 data describes a change in weighting methods and the addition of cell phone respondents, so earlier years are not directly comparable.

The repository includes a cleaned dataset (`data/cleaned/brfss_cleaned.csv`) covering **7 of the app's 23 measures** for 2011–2025: Current smoking, Binge drinking, Depression, Diabetes, General health rating, Asthma (current), and Heart attack. The app works with these right after cloning, with no API key or download needed. Asthma (current) and Heart attack include only some population groups.
To add any of the other 16 measures: run the app, open the Data Explorer page, choose a health measure and year range, and click **Refresh CDC data**. Each download is saved to `data/raw/` and merged into `data/cleaned/brfss_cleaned.csv`. Repeat for each measure you want to explore. The app creates the `data` folders the first time it runs.

## Installation
1. Clone the repository:
```
git clone https://github.com/susanpeck/cs122_python_project.git
cd cs122_python_project
```
2. Create and activate the conda environment:
```
conda create -n cs122 python=3.12
conda activate cs122
```
3. Install the required packages:
```
pip install -r requirements.txt
```
4. No data setup is needed. The cleaned dataset for 7 of the 23 measures is included (see Data sources above).

## Usage
Launch the app with:
```
python app.py
```
(If your Mac reports `command not found: python`, use `python3 app.py`.)

Then open the address shown in the terminal in a web browser (http://127.0.0.1:5001).

**Note:** the included data covers 7 of the 23 measures, and only those appear in the dropdowns at first. To explore another measure, open the Data Explorer page, choose it, and click **Refresh CDC data**. This needs an internet connection, but no API key.

Quick walkthrough:
1. **Data Explorer:** choose a health measure and use the preview filters to look at the rows. To add a measure that isn't included, choose it and click Refresh CDC data.
2. **Trends Over Time:** choose the same measure and a state, pick a group category such as Sex, and click Update plot. Download the plot or table if needed.
3. **Compare States:** choose the measure, survey response and group, then drag the year slider or press Play to see how the states change over time.

## Project structure
```
cs122_python_project
 |- LICENSE
 |- README.md
 |- .gitignore
 |- requirements.txt
 |- app.py              Flask routes for the three pages
 |- data_loader.py      CDC API download and local CSV storage
 |- data_cleaner.py     cleaning, measure list and measure notes
 |- analysis.py         Trends Over Time tables and plots
 |- state_map.py        Compare States map and tables
 |- BRFSS_*.ipynb       notebooks used to explore the data and plan the app
 |- templates           HTML pages (base, data, analysis, compare_states)
 |- static              style sheet, US state outlines, saved plots
 |- data                cleaned dataset for 7 measures (raw downloads are not tracked)
```

## Dependencies
- Python 3.10+
- Flask (web interface)
- pandas (cleaning and local data loading)
- requests (CDC Socrata API access)
- matplotlib (Trends Over Time plots)
- plotly (Compare States interactive map)

## Limitations and notes
- Known issues: the CDC withholds estimates when too few people in a group answered, so some states, years and groups show "Data not available". The District of Columbia is too small to see on the map but appears in the table. The first page load after a download can take a few seconds while the data are read.
- Data availability: federal health web pages and datasets changed availability in 2025, so the app saves downloaded data locally instead of depending on the portal at run time.
- Data scope: BRFSS is a self-reported survey, and the estimates are state-level summaries.
- Rate limits and terms of service: data.cdc.gov is a public Socrata portal. Requests without an app token are rate limited, which is fine for this app's occasional downloads. To raise the limit, set a `SOCRATA_APP_TOKEN` environment variable and the app sends it with each request.
- Planned improvements: trend line fits with significance tests, additional indicators, county-level data, or analysis of respondent-level files with survey weights.

## Author, course, and license
- Authors: Susan Peck and Kanishka Yadav
- Course: CS122 Advanced Python, San José State University, Fall 2026
- License: see the LICENSE file
