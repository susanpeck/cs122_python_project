---

editor_options: 
  markdown: 
    wrap: sentence
---

# BRFSS State Health Explorer

This project was created for SJSU Advanced Python Course CS122.

## Authors

- Susan Peck, GitHub: [susanpeck](https://github.com/susanpeck)
- Kanishka Yadav, GitHub: [kanishkay](https://github.com/kanishkay)

## Project Description

BRFSS State Health Explorer is a Flask web application for exploring state-level health survey estimates from the CDC's Behavioral Risk Factor Surveillance System (BRFSS). The app downloads BRFSS prevalence data for 23 health measures that were asked in every year from 2011 to 2025, covering the 50 states and the District of Columbia, and stores the cleaned data locally. Users can break each measure down by sex, age group, education, and the three largest race and ethnicity groups. The Trends Over Time page plots one state across the years with 95% confidence bands, and the Compare States page shows an interactive US map with a year slider. Every plot and table can be downloaded, and notes explain survey changes that affect how the results should be read.

### Screenshots

**Data Explorer** ![Data Explorer page](docs/data_explorer.png)

**Trends Over Time** ![Trends Over Time page](docs/trends_over_time.png)

**Compare States** ![Compare States page](docs/compare_states.png)

## Interface

The interface is a web application built with Flask and run locally in a web browser. Three pages are linked from the navigation bar at the top of every page.

### Data Explorer

Downloads BRFSS data from the CDC and previews the stored table. - **Refresh form:** health indicator dropdown, start year and end year boxes, group category dropdown, group value dropdown (optional), and a Refresh CDC data button. Each refresh downloads one measure and merges it into the stored data. - **Load existing local data** button, which uses the stored data without contacting the CDC. - **Summary cards:** rows loaded, measures supported, measures loaded, and years available. - **Preview filters:** indicator dropdown, state dropdown, start year and end year boxes, preview rows dropdown, Show confidence limits checkbox, and an Apply preview filters button. - **Preview table** of the stored data, with "Data not available" where the CDC withheld an estimate. - A status message after each refresh, and a note under the filters when the chosen measure has one.

### Trends Over Time

Plots one health measure for one state across the years. - **Choices:** health measure dropdown, state dropdown, group category dropdown, group dropdown, Survey Response dropdown, start year and end year boxes, Show 95% confidence bands checkbox, an Update plot button, and a Reset choices link. - **Compare survey response options checkbox:** appears only for the four measures with more than two survey responses (Diabetes, General health rating, Smoking status, Weight category). Unchecked, the plot shows one line per group in the chosen group category. Checked, it shows one line per survey response for one chosen group. - **Plot** with a plain-language title, for example "Percent of Adults Ever Diagnosed with Depression in Ohio", and footnotes inside the image. - **Estimates table** by year, with 95% confidence intervals when the bands are shown. - **Download plot (PNG)** and **Download table (CSV)** buttons, with file names that describe the choices. - The page remembers the last choices when the user leaves and returns.

### Compare States

Maps one health measure across the 50 states and DC. - **Choices:** health measure dropdown, Survey Response dropdown, group dropdown, an Update map button, and a Reset choices link. - **Interactive map:** a year slider and Play button step through 2011 to 2025. One color range is used for all years, so a darker state in a later year has a higher percent. Hovering over a state shows its percent, 95% confidence interval, and rank. States with no estimate in a year are left blank. - The map toolbar has a camera button that saves the map for the year on the slider. - **State table** of percents for every state and year, with a **Download table (CSV)** button. - The page remembers the last choices when the user leaves and returns.

## Data Collection and Storage

- **Source:** the CDC's BRFSS Prevalence Data (2011 to present), dataset ID dttw-5yxu, on data.cdc.gov.
- **Method:** `data_loader.py` sends filtered requests to the dataset's API for one measure, a range of years, the 50 states and DC, and the chosen groups. Results arrive in pages of 50,000 rows, and one refresh is limited to 250,000 rows. When the CDC asks the app to wait or a request fails temporarily, the loader waits and tries again. If a Socrata app token is set in the `SOCRATA_APP_TOKEN` environment variable, the loader includes it with each request.
- **Cleaning:** `data_cleaner.py` keeps the 50 states and DC, the years 2011 to 2025, the 23 health measures, and these groups: Overall, Female and Male, the age groups 18-24 through 65+, four education levels, and White, Black, and Hispanic adults. It converts number columns to numbers and keeps rows with a withheld estimate so the app can show "Data not available".
- **Label merges:** answer labels that changed over time are merged so each measure has the same responses in every year. Weight category labels that used "bmi" are changed to "BMI", and the health insurance answers used from 2021 on are changed to Yes and No.
- **Storage:** raw downloads are saved in `data/raw/`, the combined cleaned data in `data/cleaned/brfss_cleaned.csv`, and a record of the last refresh in `data/metadata/last_refresh.json`. A refresh replaces only the rows for the chosen measure, years, and groups, and keeps every other measure already stored.
- **Failures:** if a download or validation fails, the existing cleaned file is kept and the page shows a status message.

## Data Analysis and Visualization

- **Estimates:** each value is the CDC's weighted estimate of the percent of adults giving a survey response, with its 95% confidence interval.
- **Trends over time:** `analysis.py` filters the cleaned data for one measure, survey response, state, and group category or group, and draws the trend with matplotlib. Years with no estimate leave a gap in the line.
- **Comparisons:** the plot compares groups (for example Female and Male) for one survey response, or compares survey responses (for example Excellent through Poor) for one group.
- **State map:** `state_map.py` filters one measure, survey response, and group across every state and year, ranks the states within each year, and draws an interactive map with plotly. The map works without an internet connection, using a local copy of the Plotly library and the state outlines in `static/topojson/`.
- **Titles and notes:** titles describe each plot in plain language. Footnotes give the source, explain the shaded bands, and list years with no data. Measure notes explain definitions and survey wording changes, for example that binge drinking is defined as 5 or more drinks for men and 4 or more for women.
- **Interpretation:** the data are state-level summaries, so any pattern across states describes states and cannot be read as an effect on individuals. Percents are weighted to each state's adult population and are not age-adjusted.

## Features

- Download BRFSS state-level prevalence data from the CDC and store it locally, so the app works offline after the first download
- 23 health measures with short plain-language labels
- Groups by sex, age, education, and race and ethnicity
- Trend plots with 95% confidence bands and plain-language titles
- Comparison of groups or of survey responses within one plot
- Interactive US map with a year slider, Play button, and hover details
- PNG and CSV downloads with descriptive file names
- Measure notes and footnotes explaining definitions and missing data
- Remembered choices on both analysis pages, with a Reset choices link

## Data Sources

| Website | What is pulled | Method (API, scraping, or download) |
|----------------|-----------------|----------------------------------------|
| [data.cdc.gov](https://data.cdc.gov): BRFSS Prevalence Data (2011 to present), dataset ID dttw-5yxu | State-level prevalence estimates by year, health measure, survey response, and group | API (Socrata) |

Only 2011 and later data are used. CDC documentation for the 2011 data describes a change in weighting methods and the addition of cell phone respondents, so earlier years are not directly comparable.

The repository includes a cleaned dataset (`data/cleaned/brfss_cleaned.csv`) covering **7 of the app's 23 measures** for 2011 to 2025, with every population group: Current smoking, Binge drinking, Depression, Diabetes, General health rating, Asthma (current), and Heart attack. The app works with these right after cloning, with no API key or download needed.

To add any of the other 16 measures, start the app, open the Data Explorer, choose the measure with the full year range and all population groups, and press **Refresh CDC data**. Each download is saved to `data/raw/` and merged into `data/cleaned/brfss_cleaned.csv`. Repeat for each measure you want to explore. All 23 measures together come to about 646,000 rows. Raw downloads are not tracked by git.

## Installation

1.  Clone the repository:

```         
git clone https://github.com/susanpeck/cs122_python_project.git
cd cs122_python_project
```

2.  Create and activate a Python 3.12 environment with conda or venv.
3.  Install the required packages:

```         
pip install -r requirements.txt
```

4.  No data setup is needed. The cleaned dataset for 7 of the 23 measures is included (see Data Sources above). The app creates any missing `data` folders the first time it runs.

## Usage

Launch the app with:

```         
python app.py
```

(If your Mac reports `command not found: python`, use `python3 app.py`.)

Then open the address shown in the terminal in a web browser (<http://127.0.0.1:5001>). The app uses port 5001 because macOS AirPlay Receiver already uses Flask's default port 5000.

**Note:** the included data covers 7 of the 23 measures, and only those appear in the dropdowns at first. To explore another measure, open the Data Explorer, choose it, and press **Refresh CDC data**. This needs an internet connection, but no API key.

Quick walkthrough: 1. **Data Explorer:** choose a health indicator and use the preview filters to look at the stored rows. To add a measure that is not included, choose it and press Refresh CDC data. 2. **Trends Over Time:** choose a measure, state, and group category, then press Update plot to see the trend. Check Compare survey response options to plot every response for one group. 3. **Compare States:** choose a measure, survey response, and group, press Update map, then drag the year slider or press Play. Hover over a state for its numbers.

## Project Structure

```         
cs122_python_project
 |- LICENSE
 |- README.md
 |- .gitignore
 |- requirements.txt
 |- app.py                    Flask routes for the three pages and downloads
 |- data_loader.py            CDC API requests and local file storage
 |- data_cleaner.py           cleaning rules, the 23 measures, and measure notes
 |- analysis.py               trend filters, tables, titles, and matplotlib plots
 |- state_map.py              state filters, tables, and the plotly map
 |- BRFSS_DataExploration_v1.1.ipynb   first look at the full CDC export
 |- BRFSS_GUIPlanning_v1.0.ipynb       exploration used to choose the app's widgets
 |- BRFSS_DatasetBuild_v1.1.ipynb      exploration of the filtered data and label merges
 |- templates
 |   |- base.html             navigation bar shared by every page
 |   |- data.html             Data Explorer page
 |   |- analysis.html         Trends Over Time page
 |   |- compare_states.html   Compare States page
 |- static
 |   |- style.css
 |   |- topojson/usa_110m.json   state outlines for the offline map
 |- docs                      screenshots used in this README
 |- data/cleaned              cleaned dataset for 7 measures (raw downloads are not tracked)
```

## Dependencies

- Python 3.12
- Flask (web interface)
- pandas (cleaning and local data loading)
- requests (CDC API access)
- matplotlib (trend plots)
- plotly (interactive state map)

## Limitations and Notes

- **Known issues:** the Data Explorer rereads and recleans the full stored file on every visit, so it gets slower as more measures are downloaded. It also does not yet remember its choices between visits. On the analysis pages, the first visit after a download can take a few seconds while the data are read. The District of Columbia is too small to see on the map but appears in the table.
- **Data availability:** federal health web pages and datasets changed availability in 2025, so the app saves downloaded data locally instead of depending on the portal at run time. California, Mississippi, and Nevada have no 2025 data.
- **Data scope:** BRFSS is a self-reported survey, and the estimates are state-level summaries. The CDC withholds estimates for groups with too few respondents, which happens most often for some race and ethnicity groups and the younger age groups.
- **Survey changes:** some question or answer wording changed over the years, for example the health insurance answers in 2021 and the skin cancer and other cancer questions by 2022. Measure notes in the app point these out.
- **Rate limits and terms of service:** data.cdc.gov is a public Socrata portal. Requests without an app token may be rate limited, which is fine for this app's occasional downloads, and the app waits and retries when asked to. To raise the limit, set a `SOCRATA_APP_TOKEN` environment variable and the app sends it with each request.
- **Planned improvements:** remember choices on the Data Explorer, keep the Data Explorer's data in memory for speed, and add more analyses such as the gap between women and men over time.

## Author, Course, and License

- Authors: Susan Peck and Kanishka Yadav
- Course: CS122 Advanced Python, San José State University, Fall 2026
- License: see the LICENSE file
