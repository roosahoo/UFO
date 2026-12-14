import marimo

__generated_with = "0.25.2"
app = marimo.App(width="medium")


@app.cell
def _():
    # Imports

    import marimo as mo
    import polars as pl
    import numpy as np
    import pathlib
    import itertools
    import math
    import json
    import subprocess
    import sys
    import tempfile
    import mlflow
    import optuna

    from sklearn.cluster import DBSCAN
    from sklearn.decomposition import PCA
    from scipy.stats import spearmanr
    from scipy.optimize import linear_sum_assignment

    mo.output.clear()
    return (
        DBSCAN,
        PCA,
        itertools,
        json,
        linear_sum_assignment,
        math,
        mlflow,
        mo,
        np,
        optuna,
        pathlib,
        pl,
        spearmanr,
        subprocess,
        sys,
        tempfile,
    )


@app.cell
def _(mlflow, pathlib):
    # Constants and MLFlow config

    DATA_DIR = pathlib.Path.cwd() / "data"
    TRACKING_URI = f"sqlite:///{(DATA_DIR.parent / 'mlflow.db').resolve().as_posix()}"
    EXPERIMENT_NAME = "ufo-dbscan"

    def start_tracking_run(run_name, run_type):
        mlflow.set_tracking_uri(TRACKING_URI)
        mlflow.set_experiment(EXPERIMENT_NAME)
        return mlflow.start_run(run_name=run_name, tags={"run_type": run_type})

    return DATA_DIR, TRACKING_URI, start_tracking_run


@app.cell
def _(mo):
    mo.md("""
    # Clustering

    Wave= several reports close to each other in space and time (DBSCAN on
    x, y, t, where one day is converted to KM_PER_DAY kilometres so that EPS means
    "about X km or Y days"). We then score each wave for a track-like pattern:
    do the reports advance along one direction as time passes?

    Based on the sighting data, it is not possible to prove that the sightings involve the same UFO, but it is possible to identify waves of sightings (multiple reports occurring close to each other in both time and location) and determine whether the wave appears to follow a moving trajectory.

    !! So waves are candidates, not proof of the "same" object !! :D ^^
    """)
    return


@app.cell
def _(mo):
    baseline_eps_input = mo.ui.number(start=0.5, step=0.5, value=60.0, label='EPS')
    baseline_kpd_input = mo.ui.number(start=0.5, step=0.5, value=20.0, label='KM_PER_DAY')
    baseline_samples_input = mo.ui.number(start=2, step=1, value=5, label='MIN_SAMPLES')
    baseline_button = mo.ui.run_button(label='Run baseline', kind='success', full_width=True)

    mo.vstack([
        mo.md("## Baseline clustering"),
        mo.hstack([baseline_eps_input, baseline_kpd_input, baseline_samples_input]),
        baseline_button,
    ])
    return (
        baseline_button,
        baseline_eps_input,
        baseline_kpd_input,
        baseline_samples_input,
    )


@app.cell
def _(
    baseline_button,
    baseline_eps_input,
    baseline_kpd_input,
    baseline_samples_input,
    mo,
):
    # Wait to receive hyperparameters for the baseline run

    mo.stop(not baseline_button.value)

    EPS = float(baseline_eps_input.value)
    KM_PER_DAY = float(baseline_kpd_input.value)
    MIN_SAMPLES = int(baseline_samples_input.value)
    return EPS, KM_PER_DAY, MIN_SAMPLES


@app.cell
def _(DATA_DIR, mo, np, pl):
    # -------------------------------------------------------------------------
    # LOAD AND PREPARE THE INPUT DATA
    # -------------------------------------------------------------------------
    # This notebook reads the geocoded dataset produced by 01-fetch-clean.py. It
    # keeps source columns, removes rows that cannot be clustered, and makes a
    # stable row ID for tracing Parquet results back to this prepared dataset.

    input_path = DATA_DIR / "ufo_geocoded.parquet"
    if not input_path.is_file():
        mo.stop(True, mo.callout(f"Missing {input_path}. Run 01-fetch-clean.py first.", kind="danger"))

    raw_sightings = pl.read_parquet(input_path)
    required_columns = {"lat", "lon", "event_date", "year", "hour", "minute"}
    missing_columns = required_columns.difference(raw_sightings.columns)
    if missing_columns:
        raise ValueError(
            "The geocoded Parquet file is missing required columns: "
            + ", ".join(sorted(missing_columns))
        )

    # The geocoder currently writes event_date as text. Accept a Date column too
    # so the notebook remains usable if that output schema changes later.
    if raw_sightings.schema["event_date"] == pl.String:
        date_expression = pl.col("event_date").str.to_date(
            "%Y-%m-%d", strict=False
        )
    else:
        date_expression = pl.col("event_date").cast(pl.Date, strict=False)

    sightings = (
        raw_sightings
        .with_row_index("source_row")
        .with_columns(
            date_expression.alias("event_date"),
            pl.col("hour").cast(pl.Int64, strict=False),
            pl.col("minute").cast(pl.Int64, strict=False).fill_null(0),
        )
        .drop_nulls(["lat", "lon", "event_date", "hour", "year"])
        .filter(
            pl.col("hour").is_between(0, 23)
            & pl.col("minute").is_between(0, 59)
            & pl.col("lat").is_between(-90, 90)
            & pl.col("lon").is_between(-180, 180)
        )
        # Keep the same date/hour/minute construction as the existing wave
        # analysis so baseline and consensus results are comparable.
        .with_columns(
            (
                pl.col("event_date").cast(pl.Int32).cast(pl.Float64)
                + (pl.col("hour") + pl.col("minute") / 60.0) / 24.0
            ).alias("t_days")
        )
        .sort(["t_days", "source_row"])
        .with_row_index("sid")
    )

    if sightings.is_empty():
        raise ValueError(
            "No valid geocoded sightings remain."
        )

    # A simple equirectangular projection in kilometres, matching 05-waves.py.
    # It is adequate for this US-focused exploratory analysis, not a global map
    # projection.
    mean_latitude_radians = np.deg2rad(sightings["lat"].mean())
    KM_LAT = 111.0
    KM_LON = (
        111.0 * np.cos(mean_latitude_radians)
    )
    x_km = sightings["lon"].to_numpy() * KM_LON
    y_km = sightings["lat"].to_numpy() * KM_LAT
    t_days = sightings["t_days"].to_numpy()

    mo.md(
        f"""
        ## Prepared input

        - Geocoded input rows: **{raw_sightings.height:,}**
        - Valid sightings: **{sightings.height:,}**
        - Rows excluded before clustering: **{raw_sightings.height - sightings.height:,}**
        """
    )
    YEAR_MIN = int(sightings["year"].min())
    return KM_LAT, KM_LON, YEAR_MIN, sightings, t_days, x_km, y_km


@app.cell
def _(DBSCAN, np):
    # Find waves function returning dbscan clusters

    def find_waves(x, y, t, eps, km_per_day, min_samples):
        """Return DBSCAN labels (-1 = not in any wave) in x/y/time space."""
        X = np.column_stack([x, y, t * km_per_day])
        return DBSCAN(
            eps=eps, min_samples=min_samples, algorithm="kd_tree", n_jobs=-1
        ).fit_predict(X)

    return (find_waves,)


@app.cell
def _(
    EPS,
    KM_PER_DAY,
    MIN_SAMPLES,
    find_waves,
    mo,
    pl,
    sightings,
    t_days,
    x_km,
    y_km,
):
    # Baseline run

    labels = find_waves(x_km, y_km, t_days, EPS, KM_PER_DAY, MIN_SAMPLES)
    waves_df = sightings.with_columns(pl.Series("wave", labels))

    _in_wave = float((labels >= 0).mean())
    _n_waves = len(set(labels)) - int(-1 in labels)
    mo.callout(f"{_in_wave:.1%} of sightings belong to a wave; {_n_waves} waves", kind="success")
    return labels, waves_df


@app.cell
def _(KM_LAT, KM_LON, PCA, mo, np, pl, spearmanr, waves_df):
    # Per-wave summary and track score

    def summarize_wave(g: pl.DataFrame) -> dict:
        t_h = g["t_days"].to_numpy() * 24.0
        xy = np.column_stack([g["lon"].to_numpy() * KM_LON, g["lat"].to_numpy() * KM_LAT])

        # Main spatial direction of the wave and how well time orders the reports along it
        # All reports in the same city centroid -> no spatial direction exists
        if np.ptp(xy, axis=0).max() > 0:
            main_axis = PCA(n_components=1).fit_transform(xy).ravel()
        else:
            main_axis = np.zeros(len(xy))
        if np.ptp(t_h) > 0 and np.ptp(main_axis) > 0:
            rho = abs(spearmanr(t_h, main_axis).statistic)
        else:
            rho = np.nan

        span_km = float(np.ptp(main_axis))
        hours = float(np.ptp(t_h))

        shapes = g["shape"].value_counts(sort=True)
        return {
            "n": g.height,
            "start": g["event_date"].min(),
            "end": g["event_date"].max(),
            "duration_days": hours / 24.0,
            "span_km": span_km,
            "speed_kmh": span_km / max(hours, 1.0),
            "track_rho": float(rho),
            "top_shape": shapes["shape"][0],
            "shape_share": shapes["count"][0] / g.height,
            "states": ",".join(sorted(g["state"].unique().to_list())[:4]),
            "lat": g["lat"].mean(),
            "lon": g["lon"].mean(),
        }

    mo.stop(not waves_df.filter(pl.col("wave") >= 0).height, mo.callout("No waves found. Adjust baseline settings.", kind="danger"))
    wave_summary = pl.DataFrame(
        [
            {"wave": w[0], **summarize_wave(g)}
            for w, g in waves_df.filter(pl.col("wave") >= 0).group_by("wave")
        ]
    ).sort("n", descending=True)
    return (wave_summary,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ---
    """)
    return


@app.cell
def _(mo):
    ## Parameters for track candidates

    track_rho_input = mo.ui.slider(start=0.0, stop=1.0, step=0.05, value=0.7, show_value=True, label='Track correlation', full_width=True)
    track_shape_input = mo.ui.slider(start=0.0, stop=1.0, step=0.05, value=0.5, show_value=True, label='Shape share', full_width=True)
    track_n_input = mo.ui.number(start=2, step=1, value=8, label='Minimum reports')
    track_span_input = mo.ui.number(start=0, step=1, value=20, label='Minimum span (km)')
    track_days_input = mo.ui.number(start=1, step=1, value=14, label='Chained after (days)')
    track_button = mo.ui.run_button(label="Run track test thing", full_width=True, kind="success")

    mo.vstack([
        mo.md("## Track Candidates"),
        track_rho_input,
        track_shape_input,
        mo.hstack([track_n_input, track_span_input, track_days_input]),
        track_button
    ])
    return (
        track_button,
        track_days_input,
        track_n_input,
        track_rho_input,
        track_shape_input,
        track_span_input,
    )


@app.cell
def _(
    mo,
    pl,
    track_button,
    track_days_input,
    track_n_input,
    track_rho_input,
    track_shape_input,
    track_span_input,
    wave_summary,
):
    # Flag track candidates (thresholds are a starting point, tune by reading summaries)

    mo.stop(not track_button.value)

    candidates = wave_summary.with_columns(
        (
            (pl.col("track_rho") >= track_rho_input.value)
            & (pl.col("shape_share") >= track_shape_input.value)
            & (pl.col("n") >= track_n_input.value)
            & (pl.col("span_km") >= track_span_input.value)
        ).alias("track_candidate"),
        # Very long waves are usually busy cities chaining together, not one event
        (pl.col("duration_days") > track_days_input.value).alias("chained"),
    )

    mo.vstack([
        mo.md(f"""
        ## Waves

        - Waves: **{candidates.height:,}**
        - Track candidates: **{candidates['track_candidate'].sum():,}**
        - Probably chained: **{candidates['chained'].sum():,}**
        """),
        mo.ui.table(candidates),
    ])
    return (candidates,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ---
    """)
    return


@app.cell
def _(mo):
    permutation_runs_input = mo.ui.number(start=1, step=1, value=3, label='Permutation runs')
    permutation_seed_input = mo.ui.number(start=0, step=1, value=333, label='Random seed')
    permutation_button = mo.ui.run_button(label='Run permutation test', kind='success', full_width=True)

    mo.vstack([
        mo.md("## Permutation tests"),
        mo.hstack([permutation_runs_input, permutation_seed_input]),
        permutation_button,
    ])
    return permutation_button, permutation_runs_input, permutation_seed_input


@app.cell
def _(
    EPS,
    KM_PER_DAY,
    MIN_SAMPLES,
    find_waves,
    labels,
    mo,
    np,
    permutation_button,
    permutation_runs_input,
    permutation_seed_input,
    sightings,
    t_days,
    x_km,
    y_km,
):
    # Permutation test: shuffle times among sightings of the same year (keeps locations
    # and yearly volume). If real data forms clearly more/larger waves, they are not
    # just a density effect.

    mo.stop(not permutation_button.value)
    N_PERMUTATIONS = int(permutation_runs_input.value)
    _rng = np.random.default_rng(int(permutation_seed_input.value))
    _years = sightings["year"].to_numpy()

    def _summ(lbl):
        _ids = lbl[lbl >= 0]
        _n = len(set(_ids))
        _share = float((lbl >= 0).mean())
        _largest = int(np.bincount(_ids).max()) if _n else 0
        return _n, _share, _largest

    _real = _summ(labels)
    _perm = []
    for _ in range(N_PERMUTATIONS):
        _t = t_days.copy()
        for _y in np.unique(_years):
            _idx = np.where(_years == _y)[0]
            _t[_idx] = _rng.permutation(_t[_idx])
        _perm.append(_summ(find_waves(x_km, y_km, _t, EPS, KM_PER_DAY, MIN_SAMPLES)))

    _p = np.array(_perm)
    mo.md(f"""
    ## Permutation test ({N_PERMUTATIONS} runs)

    | | waves | share in a wave | largest wave |
    |---|---|---|---|
    | **Real data** | {_real[0]:,} | {_real[1]:.1%} | {_real[2]:,} |
    | Shuffled (mean) | {_p[:, 0].mean():,.0f} | {_p[:, 1].mean():.1%} | {_p[:, 2].mean():,.0f} |

    Real >> shuffled means the waves are genuine space-time concentrations.
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ---
    """)
    return


@app.cell
def _(mo):
    sensitivity_eps_input = mo.ui.text(value='30,60,100', label='EPS values')
    sensitivity_kpd_input = mo.ui.text(value='10,20,40', label='KM_PER_DAY values')
    sensitivity_button = mo.ui.run_button(label='Run sensitivity analysis', kind='success', full_width=True)

    mo.vstack([
        mo.md("## Sensitivity analysis"),
        mo.hstack([sensitivity_eps_input, sensitivity_kpd_input]),
        sensitivity_button,
    ])
    return sensitivity_button, sensitivity_eps_input, sensitivity_kpd_input


@app.cell
def _(
    MIN_SAMPLES,
    find_waves,
    mo,
    np,
    pl,
    sensitivity_button,
    sensitivity_eps_input,
    sensitivity_kpd_input,
    t_days,
    x_km,
    y_km,
):
    # Parameter sensitivity: stable structure should survive reasonable parameter changes

    mo.stop(not sensitivity_button.value)
    try:
        _eps_values = [float(v) for v in sensitivity_eps_input.value.split(",")]
        _kpd_values = [float(v) for v in sensitivity_kpd_input.value.split(",")]
        if not all(np.isfinite(v) and v > 0 for v in _eps_values + _kpd_values):
            raise ValueError("Values must be finite and positive")
    except ValueError as _error:
        mo.stop(True, mo.callout(str(_error), kind="danger"))


    _rows = []
    for _eps in _eps_values:
        for _kpd in _kpd_values:
            _lbl = find_waves(x_km, y_km, t_days, _eps, _kpd, MIN_SAMPLES)
            _rows.append({
                "eps": _eps,
                "km_per_day": _kpd,
                "waves": len(set(_lbl[_lbl >= 0])),
                "share_in_wave": round(float((_lbl >= 0).mean()), 3),
                "largest_wave": int(np.bincount(_lbl[_lbl >= 0]).max()) if (_lbl >= 0).any() else 0,
            })

    mo.vstack([mo.md("## Parameter sensitivity"), mo.ui.table(pl.DataFrame(_rows))])
    return


@app.cell
def _(DATA_DIR, candidates, mo, waves_df):
    # Save for the profile / app steps

    waves_df.write_parquet(DATA_DIR / "sightings_waves.parquet")
    candidates.write_parquet(DATA_DIR / "wave_summary.parquet")
    mo.callout("Saved sightings_waves.parquet and wave_summary.parquet", kind="success")
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ---
    """)
    return


@app.cell
def _(mo):
    consensus_runs_input = mo.ui.number(start=1, stop=27, step=1, value=12, label='Runs')
    consensus_fraction_input = mo.ui.slider(start=0.05, stop=1.0, step=0.05, value=0.8, show_value=True, label='Sample fraction', full_width=True)
    consensus_support_input = mo.ui.slider(start=0.0, stop=1.0, step=0.05, value=0.65, show_value=True, label='Support threshold', full_width=True)
    consensus_jaccard_input = mo.ui.slider(start=0.0, stop=1.0, step=0.05, value=0.05, show_value=True, label='Minimum Jaccard', full_width=True)
    consensus_variation_input = mo.ui.slider(start=0.05, stop=0.95, step=0.05, value=0.25, show_value=True, label='Parameter variation (fraction)', full_width=True)
    consensus_delta_input = mo.ui.number(start=1, step=1, value=1, label='MIN_SAMPLES variation')
    consensus_seed_input = mo.ui.number(start=0, step=1, value=333, label='Random seed')
    consensus_button = mo.ui.run_button(label='Run consensus analysis', kind='success', full_width=True)

    mo.vstack([
        mo.hstack([consensus_runs_input, consensus_delta_input, consensus_seed_input]),
        consensus_fraction_input,
        consensus_support_input,
        consensus_jaccard_input,
        consensus_variation_input,
        consensus_button,
    ])
    return (
        consensus_button,
        consensus_delta_input,
        consensus_fraction_input,
        consensus_jaccard_input,
        consensus_runs_input,
        consensus_seed_input,
        consensus_support_input,
        consensus_variation_input,
    )


@app.cell
def _(
    EPS,
    KM_PER_DAY,
    MIN_SAMPLES,
    consensus_button,
    consensus_delta_input,
    consensus_fraction_input,
    consensus_jaccard_input,
    consensus_runs_input,
    consensus_seed_input,
    consensus_support_input,
    consensus_variation_input,
    mo,
):
    mo.stop(not consensus_button.value)
    REFERENCE_EPS_KM_SPACE = EPS
    REFERENCE_KM_PER_DAY = KM_PER_DAY
    REFERENCE_MIN_SAMPLES = MIN_SAMPLES
    _variation = float(consensus_variation_input.value)
    _delta = int(consensus_delta_input.value)
    EPS_VALUES = (EPS * (1 - _variation), EPS, EPS * (1 + _variation))
    KM_PER_DAY_VALUES = (KM_PER_DAY * (1 - _variation), KM_PER_DAY, KM_PER_DAY * (1 + _variation))
    MIN_SAMPLES_VALUES = (max(1, MIN_SAMPLES - _delta), MIN_SAMPLES, MIN_SAMPLES + _delta)
    N_RUNS = int(consensus_runs_input.value)
    BOOTSTRAP_FRACTION = float(consensus_fraction_input.value)
    CONSENSUS_SUPPORT_THRESHOLD = float(consensus_support_input.value)
    MIN_CLUSTER_MATCH_JACCARD = float(consensus_jaccard_input.value)
    RANDOM_SEED = int(consensus_seed_input.value)
    SIGHTINGS_OUTPUT = "sightings_consensus.parquet"
    SUMMARY_OUTPUT = "consensus_summary.parquet"
    return (
        BOOTSTRAP_FRACTION,
        CONSENSUS_SUPPORT_THRESHOLD,
        EPS_VALUES,
        KM_PER_DAY_VALUES,
        MIN_CLUSTER_MATCH_JACCARD,
        MIN_SAMPLES_VALUES,
        N_RUNS,
        RANDOM_SEED,
        REFERENCE_EPS_KM_SPACE,
        REFERENCE_KM_PER_DAY,
        REFERENCE_MIN_SAMPLES,
        SIGHTINGS_OUTPUT,
        SUMMARY_OUTPUT,
    )


@app.cell
def _(
    BOOTSTRAP_FRACTION,
    CONSENSUS_SUPPORT_THRESHOLD,
    EPS_VALUES,
    KM_PER_DAY_VALUES,
    MIN_CLUSTER_MATCH_JACCARD,
    MIN_SAMPLES_VALUES,
    N_RUNS,
    RANDOM_SEED,
    find_waves,
    itertools,
    labels,
    linear_sum_assignment,
    math,
    np,
    t_days,
    x_km,
    y_km,
):
    # -------------------------------------------------------------------------
    # REFERENCE DBSCAN PARTITION
    # -------------------------------------------------------------------------
    # Consensus needs a reference partition because DBSCAN's integer cluster
    # labels have no meaning across independent runs. Later, the Hungarian
    # assignment matches each run's clusters to these reference clusters.

    reference_labels = labels
    reference_cluster_ids = np.unique(reference_labels[reference_labels >= 0])
    n_sightings = len(reference_labels)

    if len(reference_cluster_ids) == 0:
        raise ValueError(
            "The reference DBSCAN run found no clusters. Adjust the reference "
            "EPS, KM_PER_DAY, or MIN_SAMPLES before developing consensus."
        )

    parameter_grid = list(
        itertools.product(EPS_VALUES, KM_PER_DAY_VALUES, MIN_SAMPLES_VALUES)
    )
    if N_RUNS < 1:
        raise ValueError("N_RUNS must be at least 1.")
    if N_RUNS > len(parameter_grid):
        raise ValueError(
            f"N_RUNS ({N_RUNS}) cannot exceed the number of unique "
            f"parameter combinations ({len(parameter_grid)})."
        )
    if not 0 < BOOTSTRAP_FRACTION <= 1:
        raise ValueError("BOOTSTRAP_FRACTION must be in the interval (0, 1].")
    if not 0 <= CONSENSUS_SUPPORT_THRESHOLD <= 1:
        raise ValueError(
            "CONSENSUS_SUPPORT_THRESHOLD must be in the interval [0, 1]."
        )
    if not 0 <= MIN_CLUSTER_MATCH_JACCARD <= 1:
        raise ValueError(
            "MIN_CLUSTER_MATCH_JACCARD must be in the interval [0, 1]."
        )

    rng = np.random.default_rng(RANDOM_SEED)
    run_parameter_indices = rng.choice(
        len(parameter_grid), size=N_RUNS, replace=False
    )
    sampled_parameters = [parameter_grid[i] for i in run_parameter_indices]

    # A point may be absent from a bootstrap sample. Keep separate counters so
    # absent rows do not incorrectly count as disagreements.
    observed_run_count = np.zeros(n_sightings, dtype=np.int16)
    reference_agreement_count = np.zeros(n_sightings, dtype=np.int16)
    run_diagnostics = []

    # Match clusters by maximum shared membership. For a matched pair, compute
    # Jaccard overlap to reject accidental matches between unrelated clusters.
    def match_run_clusters(run_labels, sampled_indices):
        sampled_reference_labels = reference_labels[sampled_indices]
        reference_ids = np.unique(
            sampled_reference_labels[sampled_reference_labels >= 0],
        )
        run_ids = np.unique(run_labels[run_labels >= 0])

        if len(reference_ids) == 0 or len(run_ids) == 0:
            return {}, 0

        valid = (sampled_reference_labels >= 0) & (run_labels >= 0)
        reference_position = {
            int(cluster_id): position
            for position, cluster_id in enumerate(reference_ids)
        }
        run_position = {
            int(cluster_id): position
            for position, cluster_id in enumerate(run_ids)
        }

        overlap = np.zeros((len(reference_ids), len(run_ids)), dtype=np.int64)
        pair_labels, pair_counts = np.unique(
            np.column_stack(
                [
                    sampled_reference_labels[valid],
                    run_labels[valid],
                ]
            ),
            axis=0,
            return_counts=True,
        )
        for (reference_id, run_id), count in zip(pair_labels, pair_counts):
            overlap[
                reference_position[int(reference_id)],
                run_position[int(run_id)],
            ] = count

        reference_sizes = np.bincount(
            np.searchsorted(reference_ids, sampled_reference_labels[
                sampled_reference_labels >= 0
            ]),
            minlength=len(reference_ids),
        )
        run_sizes = np.bincount(
            np.searchsorted(run_ids, run_labels[run_labels >= 0]),
            minlength=len(run_ids),
        )

        row_indices, column_indices = linear_sum_assignment(-overlap)
        cluster_mapping = {}
        accepted_matches = 0
        for row_index, column_index in zip(row_indices, column_indices):
            shared = overlap[row_index, column_index]
            union = (
                reference_sizes[row_index]
                + run_sizes[column_index]
                - shared
            )
            jaccard = shared / union if union else 0.0
            if (
                shared > 0
                and jaccard >= MIN_CLUSTER_MATCH_JACCARD
            ):
                cluster_mapping[int(run_ids[column_index])] = int(
                    reference_ids[row_index]
                )
                accepted_matches += 1

        return cluster_mapping, accepted_matches

    for run_number, (eps, km_per_day, min_samples) in enumerate(
        sampled_parameters, start=1
    ):
        # Sample without replacement. This simulates the effect of some reports
        # being unavailable in a repeated analysis and limits each DBSCAN fit.
        sample_size = max(
            min_samples,
            math.ceil(n_sightings * BOOTSTRAP_FRACTION),
        )
        sample_size = min(sample_size, n_sightings)
        sampled_indices = np.sort(
            rng.choice(n_sightings, size=sample_size, replace=False)
        )

        run_labels = find_waves(
            x_km[sampled_indices],
            y_km[sampled_indices],
            t_days[sampled_indices],
            eps,
            km_per_day,
            min_samples,
        )
        cluster_mapping, matched_clusters = match_run_clusters(
            run_labels, sampled_indices
        )

        observed_run_count[sampled_indices] += 1
        matched_reference_labels = np.array(
            [cluster_mapping.get(int(label), -1) for label in run_labels],
            dtype=np.int64,
        )
        sampled_reference_labels = reference_labels[sampled_indices]
        agrees_with_reference = (
            (sampled_reference_labels >= 0)
            & (matched_reference_labels == sampled_reference_labels)
        )
        reference_agreement_count[
            sampled_indices[agrees_with_reference]
        ] += 1

        run_diagnostics.append(
            {
                "run": run_number,
                "eps": float(eps),
                "km_per_day": float(km_per_day),
                "min_samples": int(min_samples),
                "sampled_sightings": int(sample_size),
                "run_clusters": len(np.unique(run_labels[run_labels >= 0])),
                "matched_reference_clusters": int(matched_clusters),
            }
        )

    # The support denominator includes only runs that actually sampled the
    # sighting. Rows never sampled have support 0 and cannot pass the minimum
    # observed-run requirement below.
    consensus_support = np.divide(
        reference_agreement_count,
        observed_run_count,
        out=np.zeros(n_sightings, dtype=np.float64),
        where=observed_run_count > 0,
    )
    min_observed_runs = max(1, math.ceil(N_RUNS * BOOTSTRAP_FRACTION * 0.5))
    consensus_labels = np.where(
        (reference_labels >= 0)
        & (consensus_support >= CONSENSUS_SUPPORT_THRESHOLD)
        & (observed_run_count >= min_observed_runs),
        reference_labels,
        -1,
    ).astype(np.int64)
    return (
        consensus_labels,
        consensus_support,
        min_observed_runs,
        observed_run_count,
        reference_cluster_ids,
        reference_labels,
        run_diagnostics,
        sampled_parameters,
    )


@app.cell
def _(
    CONSENSUS_SUPPORT_THRESHOLD,
    N_RUNS,
    consensus_labels,
    consensus_support,
    min_observed_runs,
    mo,
    np,
    observed_run_count,
    pl,
    reference_cluster_ids,
    reference_labels,
    run_diagnostics,
    sightings,
):
    # -------------------------------------------------------------------------
    # BUILD THE TWO OUTPUT TABLES
    # -------------------------------------------------------------------------
    # The sighting-level table keeps the source fields and adds reference and
    # consensus labels. A label of -1 means "not retained in a consensus
    # cluster"; it does not mean the report is false or unimportant.

    consensus_sightings = sightings.with_columns(
        pl.Series("reference_wave", reference_labels),
        pl.Series("consensus_wave", consensus_labels),
        pl.Series("consensus_support", consensus_support),
        pl.Series("consensus_observed_runs", observed_run_count),
        pl.Series(
            "is_consensus_member",
            consensus_labels >= 0,
        ),
    )

    summary_rows = []
    for cluster_id in reference_cluster_ids:
        reference_members = reference_labels == cluster_id
        consensus_members = consensus_labels == cluster_id
        cluster_sightings = sightings.filter(
            pl.Series(reference_members)
        )
        shape_counts = (
            cluster_sightings
            .filter(pl.col("shape").is_not_null())
            .group_by("shape")
            .len()
            .sort("len", descending=True)
        )
        top_shape = (
            shape_counts["shape"][0]
            if not shape_counts.is_empty()
            else None
        )
        summary_rows.append(
            {
                "reference_wave": int(cluster_id),
                "reference_reports": int(reference_members.sum()),
                "consensus_reports": int(consensus_members.sum()),
                "retained_share": float(
                    consensus_members.sum() / reference_members.sum()
                ),
                "mean_consensus_support": float(
                    consensus_support[reference_members].mean()
                ),
                "start": cluster_sightings["event_date"].min(),
                "end": cluster_sightings["event_date"].max(),
                "lat": float(cluster_sightings["lat"].mean()),
                "lon": float(cluster_sightings["lon"].mean()),
                "top_shape": top_shape,
            }
        )

    consensus_summary = (
        pl.DataFrame(summary_rows)
        .sort("consensus_reports", descending=True)
    )
    run_diagnostics_frame = pl.DataFrame(run_diagnostics)

    reference_cluster_count = len(reference_cluster_ids)
    consensus_cluster_count = int(
        np.unique(consensus_labels[consensus_labels >= 0]).size
    )
    consensus_member_count = int((consensus_labels >= 0).sum())
    total_reference_members = int((reference_labels >= 0).sum())
    retained_reference_share = (
        consensus_member_count / total_reference_members
        if total_reference_members
        else 0.0
    )

    mo.vstack(
        [
            mo.md(
                f"""
                ## Consensus run results

                - DBSCAN runs: **{N_RUNS}**
                - Reference clusters: **{reference_cluster_count:,}**
                - Consensus clusters retained: **{consensus_cluster_count:,}**
                - Reference-cluster sightings retained: **{consensus_member_count:,}**
                  of **{total_reference_members:,}**
                  ({retained_reference_share:.1%})
                - Support threshold: **{CONSENSUS_SUPPORT_THRESHOLD:.0%}**
                - Minimum runs observed per sighting: **{min_observed_runs}**
                """
            ),
            mo.md("### Per-run settings and matching diagnostics"),
            mo.ui.table(run_diagnostics_frame),
            mo.md("### Largest consensus clusters"),
            mo.ui.table(consensus_summary.head(30)),
        ]
    )
    return (
        consensus_cluster_count,
        consensus_member_count,
        consensus_sightings,
        consensus_summary,
        retained_reference_share,
        run_diagnostics_frame,
    )


@app.cell
def _(candidates, consensus_summary, mo):
    combined_summary = candidates.join(
        consensus_summary.select("reference_wave", "consensus_reports", "retained_share", "mean_consensus_support"),
        left_on="wave", right_on="reference_wave", how="left", validate="1:1",
    )
    mo.vstack(
        [mo.md("## Combined wave and stability report"),
         mo.ui.table(combined_summary)]
    )
    return (combined_summary,)


@app.cell
def _(
    DATA_DIR,
    SIGHTINGS_OUTPUT,
    SUMMARY_OUTPUT,
    consensus_sightings,
    consensus_summary,
    mo,
):
    # -------------------------------------------------------------------------
    # SAVE SEPARATE PARQUET OUTPUTS
    # -------------------------------------------------------------------------
    # These are deliberately new filenames. The existing DBSCAN outputs
    # sightings_waves.parquet and wave_summary.parquet remain untouched.

    sightings_output_path = DATA_DIR / SIGHTINGS_OUTPUT
    summary_output_path = DATA_DIR / SUMMARY_OUTPUT
    consensus_sightings.write_parquet(sightings_output_path)
    consensus_summary.write_parquet(summary_output_path)
    mo.callout(f"Saved {sightings_output_path} and {summary_output_path}", kind="success")
    consensus_saved = True
    return (consensus_saved,)


@app.cell
def _(DATA_DIR, combined_summary):
    combined_summary.write_parquet(DATA_DIR / "wave_summary_combined.parquet")
    return


@app.cell
def _(mo):
    tracking_enabled = mo.ui.checkbox(value=True, label="Enable MLflow tracking")
    tracking_enabled
    return (tracking_enabled,)


@app.cell
def _(
    BOOTSTRAP_FRACTION,
    CONSENSUS_SUPPORT_THRESHOLD,
    DATA_DIR,
    EPS_VALUES,
    KM_PER_DAY_VALUES,
    MIN_CLUSTER_MATCH_JACCARD,
    MIN_SAMPLES_VALUES,
    N_RUNS,
    RANDOM_SEED,
    REFERENCE_EPS_KM_SPACE,
    REFERENCE_KM_PER_DAY,
    REFERENCE_MIN_SAMPLES,
    SUMMARY_OUTPUT,
    TRACKING_URI,
    YEAR_MIN,
    consensus_cluster_count,
    consensus_member_count,
    consensus_saved,
    json,
    mlflow,
    mo,
    retained_reference_share,
    run_diagnostics_frame,
    sampled_parameters,
    start_tracking_run,
    tracking_enabled,
):
    # -------------------------------------------------------------------------
    # MLflow TRACKING
    # -------------------------------------------------------------------------
    # Tracking is on by default. A SQLite database stores experiment metadata
    # in <project root>/mlflow.db; MLflow stores artifacts locally as well.
    # The database path is derived from DATA_DIR, so the notebook can be
    # launched from the project root as documented above. Set ENABLE_MLFLOW
    # to False only if you intentionally want a run without tracking.

    mo.stop(not consensus_saved)
    if tracking_enabled.value:
        with start_tracking_run("dbscan-consensus", "consensus_validation"):
            # Log the settings required to reproduce and compare this run.
            mlflow.log_params(
                {
                    "year_min": YEAR_MIN,
                    "reference_eps_km_space": REFERENCE_EPS_KM_SPACE,
                    "reference_km_per_day": REFERENCE_KM_PER_DAY,
                    "reference_min_samples": REFERENCE_MIN_SAMPLES,
                    "eps_values": str(EPS_VALUES),
                    "km_per_day_values": str(KM_PER_DAY_VALUES),
                    "min_samples_values": str(MIN_SAMPLES_VALUES),
                    "n_runs": N_RUNS,
                    "bootstrap_fraction": BOOTSTRAP_FRACTION,
                    "consensus_support_threshold": CONSENSUS_SUPPORT_THRESHOLD,
                    "min_cluster_match_jaccard": MIN_CLUSTER_MATCH_JACCARD,
                    "random_seed": RANDOM_SEED,
                    "parameter_combinations": json.dumps(sampled_parameters),
                }
            )
            mlflow.log_metric("consensus_cluster_count", consensus_cluster_count)
            mlflow.log_metric("consensus_member_count", consensus_member_count)
            mlflow.log_metric(
                "retained_reference_share",
                retained_reference_share,
            )
            mlflow.log_metric("dbscan_run_count", run_diagnostics_frame.height)
            mlflow.log_text(
                json.dumps(run_diagnostics_frame.to_dicts(), indent=2),
                "run_diagnostics.json",
            )
            mlflow.log_artifact(str(DATA_DIR / SUMMARY_OUTPUT))
        mo.callout(f"MLflow consensus run logged to {TRACKING_URI}", kind="success")
    return


@app.cell
def _(np, subprocess, sys, tempfile):
    # Timeout function, yes it's vibecoded, no I don't know how it works

    def dbcv_with_timeout(X, labels, timeout):
        with tempfile.TemporaryDirectory() as tmp:
            path = f"{tmp}/dbcv_input.npz"

            np.savez(path, X=X, labels=labels)

            code = """
    import sys
    import numpy as np
    from hdbscan.validity import validity_index

    with np.load(sys.argv[1]) as data:
        score = validity_index(data["X"], data["labels"])

    print(float(score))
    """

            result = subprocess.run(
                [sys.executable, "-c", code, path],
                capture_output=True,
                text=True,
                timeout=timeout,
                check=True,
            )

            return float(result.stdout.strip().splitlines()[-1])

    return (dbcv_with_timeout,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ---
    """)
    return


@app.cell
def _(mo):
    # semi-visual UI to set hyperparamter ranges and batch number + timeout for DBCV

    batch_input = mo.ui.number(
        start=1,
        step=1,
        value=1,
        label="Batch number"
    )

    timeout_input = mo.ui.number(
        start=1,
        step=1,
        value=600,
        label="DBCV timeout"
    )

    eps_slider = mo.ui.range_slider(
        start=2.0,
        stop=100.0,
        step=0.5,
        value=[58.0, 62.0],
        label="EPS",
        show_value=True,
        full_width=True
    )

    samples_slider = mo.ui.range_slider(
        start=1,
        stop=100,
        step=1,
        value=[3, 7],
        label="MIN_SAMPLES",
        show_value=True,
        full_width=True
    )

    kpd_slider = mo.ui.range_slider(
        start=1.0,
        stop=100.0,
        step=0.5,
        value=[18.0, 22.0],
        label="KM_PER_DAY",
        show_value=True,
        full_width=True
    )

    trials_input = mo.ui.number(
        start=1,
        step=1,
        value=100,
        label="Number of trials"
    )

    consensus_input = mo.ui.checkbox(
        value=False,
        label="Random trial collection (skip DBCV)"
    )

    log_button = mo.ui.run_button(
        label="RUN!!! 🏃🏃🏃",
        kind="success",
        full_width=True
    )

    mo.vstack([
        mo.md("## Randomized trials"),
        mo.hstack([batch_input, timeout_input, trials_input]),
        mo.md("**Random trial collection vs. DBCV optimization:**"),
        consensus_input,
        mo.md("### Hyperparameters"),
        eps_slider,
        samples_slider,
        kpd_slider,
        log_button
    ])
    return (
        batch_input,
        consensus_input,
        eps_slider,
        kpd_slider,
        log_button,
        samples_slider,
        timeout_input,
        trials_input,
    )


@app.cell
def _(
    batch_input,
    consensus_input,
    dbcv_with_timeout,
    eps_slider,
    find_waves,
    kpd_slider,
    log_button,
    mlflow,
    mo,
    np,
    optuna,
    pl,
    samples_slider,
    sightings,
    start_tracking_run,
    subprocess,
    t_days,
    tempfile,
    timeout_input,
    tracking_enabled,
    trials_input,
    x_km,
    y_km,
):
    mo.stop(not log_button.value)

    BATCH = int(batch_input.value)
    DBCV_TIMEOUT = int(timeout_input.value)
    N_TRIALS = int(trials_input.value)
    MIN_EPS, MAX_EPS = eps_slider.value
    MIN_MIN_SAMPLES, MAX_MIN_SAMPLES = map(
        int, samples_slider.value
    )
    MIN_KM_PER_DAY, MAX_KM_PER_DAY = kpd_slider.value
    CONSENSUS_MODE = consensus_input.value

    run_type = "random_trial_collection" if CONSENSUS_MODE else "dbcv_optimization"
    _messages = []

    def dbscan_experiment(trial):
        # Hyperparameter ranges
        eps = trial.suggest_float("eps", MIN_EPS, MAX_EPS)
        min_samples = trial.suggest_int(
            "min_samples", MIN_MIN_SAMPLES, MAX_MIN_SAMPLES
        )
        km_per_day = trial.suggest_float(
            "km_per_day", MIN_KM_PER_DAY, MAX_KM_PER_DAY
        )

        # MLFlow
        with start_tracking_run(f"Batch {BATCH} Run {trial.number}", run_type):
            mlflow.set_tag("batch", str(BATCH))
            labels = find_waves(
                x_km, y_km, t_days, eps, km_per_day, min_samples
            )

            # Save info on sightings associated with clusters into a parquet file
            assignments = pl.DataFrame({
                "sid": sightings["sid"],
                "wave": labels
            })
            with tempfile.TemporaryDirectory() as tmp:
                path = f"{tmp}/assignments.parquet"
                assignments.write_parquet(path)
                mlflow.log_artifact(path)

            # reconstructing X like inside the find_waves function for use with DBCV
            X = np.column_stack([
                x_km, y_km, t_days * km_per_day
            ]).astype(np.float64)

            wave_sizes = np.bincount(labels[labels >= 0])
            n_waves = len(set(labels) - {-1})
            in_wave = float(np.mean(labels >= 0) * 100)

            # confirmation that DBSCAN clustering was successful and we're waiting for DBCV to run
            _messages.append(mo.callout(f"Trial {trial.number}: DBSCAN complete", kind="info"))

            metrics = {
                "percentage of sightings in waves": in_wave,
                "number of waves": n_waves,
                "largest wave": int(wave_sizes.max()) if wave_sizes.size else 0,
                "median wave size": float(np.median(wave_sizes)) if wave_sizes.size else 0,
            }

            # Log everything we already know
            mlflow.log_params({
                "eps": eps,
                "km_per_day": km_per_day,
                "min_samples": min_samples,
            })

            mlflow.log_metrics(metrics)

            # if consensus-based validation is selected, skip DBCV
            if CONSENSUS_MODE:
                mlflow.set_tag("purpose", "random_trial_collection")
                return in_wave

            # DBCV with timeout
            if n_waves < 2:
                dbcv = -1.0
            else:
                try:
                    dbcv = dbcv_with_timeout(
                        X, labels, timeout=DBCV_TIMEOUT
                    )
                except subprocess.TimeoutExpired:
                    dbcv = None

            # recording the outcome
            if dbcv is None:
                mlflow.set_tag("timeout", "true")
                mlflow.set_tag("trial_status", "pruned")

                _messages.append(mo.callout(f"Trial {trial.number}: DBCV timed out", kind="danger"))
            else:
                mlflow.set_tag("timeout", "false")
                mlflow.set_tag("trial_status", "complete")
                mlflow.log_metric("dbcv", float(dbcv))

        # raise TrialPruned if valid DBCV value wasn't returned
        if dbcv is None:
            raise optuna.TrialPruned("DBCV timed out")
        return dbcv

    mo.stop(not tracking_enabled.value, mo.callout("Enable MLflow tracking to run experiments.", kind="info"))

    study = optuna.create_study(
        direction="maximize",
        sampler=(
            optuna.samplers.RandomSampler(seed=333)
            if CONSENSUS_MODE
            else optuna.samplers.TPESampler()
        )
    )

    with mo.status.spinner(title="Running Optuna trials"):
        study.optimize(dbscan_experiment, n_trials=N_TRIALS)

    mo.callout("👽 Optuna study finished", kind="success")
    return


if __name__ == "__main__":
    app.run()
