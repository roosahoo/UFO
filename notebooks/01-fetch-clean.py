import marimo

__generated_with = "0.25.2"
app = marimo.App(width="medium")


@app.cell
def _():
    # Imports

    import marimo as mo
    import polars as pl
    import altair as alt

    import pathlib
    import zipfile
    from urllib.error import URLError
    from urllib.request import urlretrieve

    # Set the altair data transformer to Vegafusion to allow processing of larger dataframes

    alt.data_transformers.enable("vegafusion")
    mo.output.clear()
    return URLError, mo, pathlib, pl, urlretrieve, zipfile


@app.cell
def _(pathlib):
    # Set paths for data plus other constants

    ROOT_DIR = pathlib.Path.cwd()
    DATA_DIR = pathlib.Path.cwd() / "data"
    DATA_RAW_PATH = DATA_DIR / "data_raw.csv"
    DATA_CLEAN_PATH = DATA_DIR / "data_clean.csv"
    POPULATION_DATA_PATH = DATA_DIR / "population.csv"
    NORMALIZED_DATA_PATH = DATA_DIR / "sightings_per_capita.csv"

    GEONAMES_ZIP = DATA_DIR / "US.zip"
    GEONAMES_TXT = DATA_DIR / "US.txt"

    DEFAULT_URL = "https://raw.githubusercontent.com/LinkWentz/nuforc-dataset/refs/heads/master/nuforc_events_complete.csv"
    GEONAMES_DEFAULT_URL = "https://download.geonames.org/export/dump/US.zip"

    GAZ_COLS = ["name", "state", "lat", "lon", "pop"]

    ERROR_MSG = "⚠️ Error: %s"
    return (
        DATA_CLEAN_PATH,
        DATA_DIR,
        DATA_RAW_PATH,
        DEFAULT_URL,
        ERROR_MSG,
        GEONAMES_DEFAULT_URL,
        GEONAMES_TXT,
        GEONAMES_ZIP,
        NORMALIZED_DATA_PATH,
        POPULATION_DATA_PATH,
    )


@app.cell
def _(DEFAULT_URL, mo):
    # Interface for fetching the dataset from a remote URL

    url_field = mo.ui.text(
        value = DEFAULT_URL,
        label = "Dataset URL",
        full_width = True
    )

    proceed_button = mo.ui.run_button(
        label = "Proceed"
    )

    delete_button = mo.ui.run_button(
        label = "Delete CSVs"
    )

    mo.vstack([
        mo.md("## Fetch dataset"),
        url_field,
        mo.hstack([
            proceed_button,
            delete_button
        ]),
        mo.md(
            "Clicking **Proceed** will fetch fresh datasets if none exist in the data directory."
        )
    ])
    return delete_button, proceed_button, url_field


@app.cell
def _(DATA_DIR, delete_button, mo):
    # Remove pre-existing CSV files from the data directory

    mo.stop(not delete_button.value)

    csv_deletion_count = 0

    for csv_file in DATA_DIR.glob("*.csv"):
        csv_file.unlink()
        csv_deletion_count += 1

    mo.callout(
        mo.md(f"Deleted {csv_deletion_count} CSV files from `{DATA_DIR}`"),
        kind = "info"
    )
    return


@app.cell
def _(
    DATA_RAW_PATH,
    ERROR_MSG,
    URLError,
    mo,
    proceed_button,
    url_field,
    urlretrieve,
):
    # Downloading the dataset, will only run after clicking the button

    mo.stop(not proceed_button.value)

    sighting_data = False

    if not DATA_RAW_PATH.exists():

        try:
            urlretrieve(url_field.value, DATA_RAW_PATH)
            fetch_status = mo.callout(
                mo.md(f"👽 Sighting data saved to `{DATA_RAW_PATH}`"),
                kind = "success"
            )
            sighting_data = True

        except (ValueError, URLError) as error:
            print(ERROR_MSG % error)
            fetch_status = mo.callout(
                ERROR_MSG % error,
                kind = "danger"
            )

    else:
        fetch_status = mo.callout(
            mo.md(f"👀 Raw dataset already exists at `{DATA_RAW_PATH}`"),
            kind = "info"
        )
        sighting_data = True

    mo.vstack([
        fetch_status
    ])
    return (sighting_data,)


@app.cell
def _(
    ERROR_MSG,
    POPULATION_DATA_PATH,
    URLError,
    mo,
    sighting_data,
    urlretrieve,
):
    # Fetch the dataset for historical US state population

    mo.stop(not sighting_data)

    POPULATION_DATASET_URL = "https://raw.githubusercontent.com/JoshData/historical-state-population-csv/refs/heads/main/historical_state_population_by_year.csv"

    population_data = False

    if not POPULATION_DATA_PATH.exists():
        try:
            urlretrieve(POPULATION_DATASET_URL, POPULATION_DATA_PATH)
            population_status = mo.callout(
                mo.md(f"👽 Population data saved to `{POPULATION_DATA_PATH}`"),
                kind = "success"
            )
            population_data = True

        except (ValueError, URLError) as error:
            population_status = mo.callout(
                ERROR_MSG % error,
                kind = "danger"
            )

    else:
        population_status = mo.callout(
            mo.md(f"👀 Raw dataset already exists at `{POPULATION_DATA_PATH}`"),
            kind = "info"
        )
        population_data = True

    mo.vstack([
        population_status
    ])
    return (population_data,)


@app.cell
def _():
    # Constants for data cleaning

    YEAR_CUTOFF = 1960
    VALID_STATES = [
        "AL", "AK", "AZ", "AR", "CA", "CO", "CT", "DE", "FL", "GA",
        "HI", "ID", "IL", "IN", "IA", "KS", "KY", "LA", "ME", "MD",
        "MA", "MI", "MN", "MS", "MO", "MT", "NE", "NV", "NH", "NJ",
        "NM", "NY", "NC", "ND", "OH", "OK", "OR", "PA", "RI", "SC",
        "SD", "TN", "TX", "UT", "VT", "VA", "WA", "WV", "WI", "WY"
    ]
    return VALID_STATES, YEAR_CUTOFF


@app.cell
def _(DATA_RAW_PATH, mo, pl, population_data, sighting_data):
    # Loading the data if previous cells were executed successfully

    datasets = all([
        sighting_data,
        population_data
    ])

    mo.stop(not datasets)

    # Load the raw data CSV and convert times into valid values

    df_raw = pl.read_csv(DATA_RAW_PATH).with_columns(
        [
            pl.col("event_date").str.to_date("%Y-%m-%d"),
            pl.col("year", "month", "day", "hour", "minute").cast(pl.Int64)
        ]
    )

    df_loaded = True
    return df_loaded, df_raw


@app.cell
def _(DATA_CLEAN_PATH, VALID_STATES, YEAR_CUTOFF, df_loaded, df_raw, mo, pl):
    # Cleanup!

    mo.stop(not df_loaded)

    if not DATA_CLEAN_PATH.exists():
        with mo.status.spinner(
            title = "Cleanup in progress",
            subtitle = "Getting started..."
        ) as cleanup_spinner:

            # Remove null values
            cleanup_spinner.update(subtitle = "Removing null values")
            df_1 = df_raw.drop_nulls()
            removed_null = len(df_raw) - len(df_1)

            # Remove sightings before cutoff year
            cleanup_spinner.update(subtitle = f"Removing pre-{YEAR_CUTOFF} sightings")
            df_2 = df_1.filter(
                pl.col("year") >= YEAR_CUTOFF
            )
            removed_year_cutoff = len(df_1) - len(df_2)

            # Remove sightings with invalid state
            cleanup_spinner.update(subtitle = "Removing sightings with invalid states")
            df_3 = df_2.filter(
                pl.col("state").is_in(VALID_STATES)
            )
            removed_invalid_states = len(df_3) - len(df_2)

            # Remove events with invalid hour/minute information
            cleanup_spinner.update(subtitle = "Removing sightings with invalid time")
            df_4 = df_3.filter(
                pl.col("hour").is_between(0, 23) &
                pl.col("minute").is_between(0,59)
            )
            removed_invalid_times = len(df_3) - len(df_4)

            # Write the cleaned dataframe to a new CSV
            cleanup_spinner.update(subtitle = "Saving the cleaned dataset")
            df_4.write_csv(DATA_CLEAN_PATH, separator = ",")

        cleanup_status = mo.callout(
            mo.md(f"👽 Clean dataset saved to `{DATA_CLEAN_PATH}`"),
            kind = "success"
        )

    else:
        cleanup_status = mo.callout(
            mo.md(f"👀 Clean dataset already exists at `{DATA_CLEAN_PATH}`"),
            kind = "info"
        )

    mo.vstack([
        cleanup_status
    ])

    cleanup_done = True
    return (cleanup_done,)


@app.cell
def _(DATA_CLEAN_PATH, POPULATION_DATA_PATH, cleanup_done, mo, pl):
    # Load the population data to a dataframe for normalization of sighting counts

    mo.stop (not cleanup_done)

    sighting_df = pl.read_csv(
        DATA_CLEAN_PATH
    )

    population_df = pl.read_csv(
        POPULATION_DATA_PATH,
        new_columns = [
            "state",
            "year",
            "population"
        ]
    )
    return population_df, sighting_df


@app.cell
def _(pl, sighting_df):
    # Create an aggregate dataframe for sightings per year and state

    aggregate = (
        sighting_df
        .group_by(["state", "year"])
        .agg(
            pl.len().alias("sightings")
        )
        .sort(["state", "year"])
    )
    return (aggregate,)


@app.cell
def _(aggregate, cleanup_done, mo, pl, population_df):
    # Join aggregate df with population df for normalized sightings per 100k

    mo.stop(not cleanup_done)

    normalized = (
        population_df
        .filter(
            pl.col("year").is_between(1960, 2021)
        )
        .join(
            aggregate,
            on = ["state", "year"],
            how = "left",
            validate = "1:1"
        )
        .with_columns(
            pl.col("sightings").fill_null(0)
        )
        .with_columns(
            (
                pl.col("sightings")
                / pl.col("population")
                * 100_000
            ).alias("sightings_per_100k")
        )
    )

    mo.callout(
        "👽 Normalization per annual capita successful",
        kind = "success"
    )
    return (normalized,)


@app.cell
def _(NORMALIZED_DATA_PATH, mo, normalized):
    if not NORMALIZED_DATA_PATH.exists():
        normalized.write_csv(NORMALIZED_DATA_PATH, separator = ",")
        normalized_csv_status = mo.callout(
            mo.md(f"👽 Sightings per capita saved to `{NORMALIZED_DATA_PATH}`"),
            kind = "success"
        )
    else:
        normalized_csv_status = mo.callout(
            mo.md(f"👀 Normalized dataset already exists at `{NORMALIZED_DATA_PATH}`"),
            kind = "info"
        )

    normalized_csv_status

    part1_done = True
    return (part1_done,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Geocodes

    The dataset has no coordinates, so we derive them from the `city` + `state` pair
    using the GeoNames US gazetteer (all populated places, not just large cities).
    The coordinate is the city centroid, which is accurate enough for wave detection.
    """)
    return


@app.cell
def _(
    DATA_DIR,
    GEONAMES_DEFAULT_URL,
    GEONAMES_TXT,
    GEONAMES_ZIP,
    mo,
    part1_done,
    urlretrieve,
    zipfile,
):
    mo.md("**😴 Waiting for previous cells to finish**")

    mo.stop(not part1_done)
    mo.output.clear()

    geonames_ok = GEONAMES_TXT.exists()
    if not geonames_ok:
        try:
            urlretrieve(GEONAMES_DEFAULT_URL, GEONAMES_ZIP)
            with zipfile.ZipFile(GEONAMES_ZIP) as _z:
                _z.extract("US.txt", DATA_DIR)
            geonames_ok = True
            geonames_status = mo.callout(
                "GeoNames downloaded",
                kind = "success"
            )
        except Exception as _e:
            geonames_status = mo.callout(
                f"GeoNames download failed, falling back to geonamescache: {_e}",
                kind = "danger"
            )
    else:
        geonames_status = mo.callout(
            "GeoNames already present",
            kind = "info"
        )

    geonames_status
    return (geonames_ok,)


@app.cell
def _(GEONAMES_TXT, geonames_ok, mo, pl):
    if geonames_ok:
        # GeoNames columns (0-indexed): 1 name, 2 asciiname, 4 lat, 5 lon,
        # 6 feature class, 10 admin1 (state), 14 population
        _raw = pl.read_csv(
            GEONAMES_TXT,
            separator="\t",
            has_header=False,
            quote_char=None,
            infer_schema_length=0,
        ).select(
            pl.col("column_1").alias("name"),
            pl.col("column_2").alias("ascii"),
            pl.col("column_4").alias("lat"),
            pl.col("column_5").alias("lon"),
            pl.col("column_6").alias("fclass"),
            pl.col("column_10").alias("state"),
            pl.col("column_14").alias("pop"),
        )
        _places = _raw.filter(pl.col("fclass") == "P").with_columns(
            pl.col("lat").cast(pl.Float64),
            pl.col("lon").cast(pl.Float64),
            pl.col("pop").cast(pl.Int64),
        )
        gazetteer = pl.concat(
            [
                _places.select(pl.col("name"), "state", "lat", "lon", "pop"),
                _places.select(pl.col("ascii").alias("name"), "state", "lat", "lon", "pop"),
            ]
        )
    else:
        import geonamescache

        _gc = geonamescache.GeonamesCache()
        gazetteer = pl.DataFrame(
            [
                {"name": c["name"], "state": c["admin1code"], "lat": c["latitude"],
                 "lon": c["longitude"], "pop": c["population"]}
                for c in _gc.get_cities().values()
                if c["countrycode"] == "US"
            ]
        )

    mo.md(f"**Gazetteer rows:** {gazetteer.height}")
    return (gazetteer,)


@app.cell
def _(pl):
    # Name normalization: same function for both sightings and gazetteer

    def normalize_name(col: str) -> pl.Expr:
        return (
            pl.col(col)
            .str.to_lowercase()
            .str.replace_all(r"\(.*?\)", " ")          # drop unrelevant
            .str.split("/").list.first()               # "A / B" -> "A"
            .str.replace_all(r"\bst\.?\s", "saint ")
            .str.replace_all(r"\bste\.?\s", "sainte ")
            .str.replace_all(r"\bft\.?\s", "fort ")
            .str.replace_all(r"\bmt\.?\s", "mount ")
            .str.replace(r"^n\.?\s", "north ")           # "N. Las Vegas"
            .str.replace_all(r"[^a-z0-9 ]", " ")
            .str.replace_all(r"\s+", " ")
            .str.strip_chars()
        )

    return (normalize_name,)


@app.cell
def _(gazetteer, mo, normalize_name, pl):
    # One row per (name, state): the largest place wins (Clinton, Hudson...)

    gaz = (
        gazetteer
        .with_columns(normalize_name("name").alias("city_key"))
        .filter(pl.col("city_key") != "")
        .sort("pop", descending=True)
        .unique(subset=["city_key", "state"], keep="first", maintain_order=True)
        .select("city_key", "state", "lat", "lon")
    )
    mo.md(f"**Unique (name, state) pairs:** {gaz.height}")
    return (gaz,)


@app.cell
def _(gaz, normalize_name, pl, sighting_df):
    # Join coordinates onto the sightings

    # ufo = pl.read_csv("data/data_clean.csv")
    # NOTE TO SELF: ufo = sightings_df

    # Rows whose city is tagged as foreign carry a wrong US state code
    _foreign = pl.col("city").str.contains(r"(?i)\((canada|mexico|uk|australia)")

    ufo_geo = (
        sighting_df
        .with_columns(
            normalize_name("city").alias("city_key"),
            _foreign.alias("is_foreign"),
        )
        .join(gaz, on=["city_key", "state"], how="left")
        .with_columns(
            pl.when(pl.col("is_foreign"))
            .then(None).otherwise(pl.col("lat")).alias("lat"),
            pl.when(pl.col("is_foreign"))
            .then(None).otherwise(pl.col("lon")).alias("lon"),
        )
    )

    assert ufo_geo.height == sighting_df.height, "Join duplicated rows!"
    return (ufo_geo,)


@app.cell
def _(mo, ufo_geo):
    # Match rate and quality check

    _total = ufo_geo.height
    _hit = ufo_geo["lat"].is_not_null().sum()
    _foreign = ufo_geo["is_foreign"].sum()
    _rate = _hit / _total

    mo.md(f"""
    ## Match rate

    - Total sightings: **{_total:,}**
    - Geocoded: **{_hit:,}** (**{_rate:.1%}**)
    - Tagged as foreign (dropped): {_foreign:,}
    - Verdict: {"sufficient (≥ 85 %)" if _rate >= 0.85 else "below 85 %, see the unmatched names below"}
    """)
    return


@app.cell
def _(mo, pl, ufo_geo):
    # Most common places left ungeocoded -> shows what to clean up

    unmatched = (
        ufo_geo
        .filter(pl.col("lat").is_null() & ~pl.col("is_foreign"))
        .group_by("city", "state")
        .agg(pl.len().alias("n"))
        .sort("n", descending=True)
        .head(40)
    )
    mo.ui.table(unmatched)
    return


@app.cell
def _(mo, pl, ufo_geo):
    # Sanity check: coordinates fall in the right state (rough bbox check)

    _bounds = (
        ufo_geo.drop_nulls("lat")
        .group_by("state")
        .agg(
            pl.col("lat").min().alias("lat_min"), pl.col("lat").max().alias("lat_max"),
            pl.col("lon").min().alias("lon_min"), pl.col("lon").max().alias("lon_max"),
            pl.col("lat").std().alias("lat_std"),
        )
        .with_columns(((pl.col("lat_max") - pl.col("lat_min"))).alias("lat_span"))
        .sort("lat_span", descending=True)
    )
    mo.vstack([
        mo.md("**Sanity check:** states whose points are spread the widest "
              "(AK/HI/TX are naturally large, others suggest wrong matches)"),
        mo.ui.table(_bounds.head(12)),
    ])
    return


@app.cell
def _(DATA_DIR, mo, ufo_geo):
    # Save for the next step

    out = ufo_geo.drop("is_foreign")
    out.write_parquet(DATA_DIR / "ufo_geocoded.parquet")
    mo.md(f"**Saved with coordinates:** {out.drop_nulls("lat").height}")
    return


if __name__ == "__main__":
    app.run()
