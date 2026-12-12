import marimo

__generated_with = "0.25.2"
app = marimo.App(width="medium")


@app.cell
def _():
    import itertools
    import math
    import textwrap
    from pathlib import Path

    import marimo as mo
    import numpy as np
    import polars as pl
    from scipy.optimize import linear_sum_assignment
    from sklearn.cluster import DBSCAN

    DATA_DIR = Path.cwd() / "data"
    return (
        DATA_DIR,
        DBSCAN,
        itertools,
        linear_sum_assignment,
        math,
        mo,
        np,
        pl,
        textwrap,
    )


@app.cell
def _(mo, textwrap):
    mo.md(
        textwrap.dedent(
            r"""
        # DBSCAN consensus clustering — development notebook

        This notebook is a separate, experimental consensus-clustering workflow.
        It does **not** replace `05-waves.py` or modify its outputs.

        ## What this notebook does

        1. Reads `data/ufo_geocoded.parquet` and prepares the same location/time
           features used by the existing DBSCAN wave analysis.
        2. Runs one reference DBSCAN clustering on all eligible sightings.
        3. Runs DBSCAN repeatedly on bootstrap samples, with nearby parameter
           settings.
        4. Matches each run's cluster IDs to the reference clusters by maximum
           overlap. DBSCAN labels such as `0` and `1` are arbitrary between
           runs, so they must not be compared directly.
        5. Gives each reference-cluster sighting a support score: the fraction
           of runs in which it was observed and assigned to its matched
           reference cluster.
        6. Marks sightings as consensus members only when their support passes
           the selected threshold.
        7. Writes separate Parquet files for inspection and later use.

        This is a **reference-anchored consensus prototype**, not a universal
        consensus algorithm: it can stabilize or remove membership from
        reference DBSCAN clusters, but it does not discover a wholly new cluster
        absent from the reference run. Always inspect the results and compare
        them with the original DBSCAN analysis.


        ## Important integration note

        The current NiceGUI app reads `sightings_waves.parquet` and
        `wave_scores.parquet`, not the consensus outputs. This notebook is
        therefore ready for developing and inspecting consensus results, but
        the NiceGUI application will not display them until it is deliberately
        updated in a separate change. Do not rename the consensus outputs to
        the DBSCAN filenames: downstream notebooks and the existing app expect
        their current schemas and meanings.

        ## Interpretation

        `consensus_support` is a stability score from these repeated runs. It
        is **not** a probability that reports describe the same object. Source
        locations are city centroids, and reported times inherit the existing
        pipeline's time convention.
        """
        )
    )
    return


@app.cell
def _():
    # -------------------------------------------------------------------------
    # SETTINGS TO EDIT
    # -------------------------------------------------------------------------
    # Keep these values near the existing DBSCAN settings initially. Change a
    # small number of parameters at a time so that changes in stability remain
    # understandable.

    YEAR_MIN = 2000

    # Reference run: its cluster membership is the anchor to which all repeated
    # DBSCAN runs are aligned. These mirror notebooks/05-waves.py.
    REFERENCE_EPS_KM_SPACE = 60.0
    REFERENCE_KM_PER_DAY = 20.0
    REFERENCE_MIN_SAMPLES = 5

    # Candidate settings are sampled without replacement from this Cartesian
    # grid. They should be a reasonable neighborhood around the reference
    # parameters, rather than a collection of unrelated configurations.
    EPS_VALUES = (45.0, 60.0, 75.0)
    KM_PER_DAY_VALUES = (15.0, 20.0, 25.0)
    MIN_SAMPLES_VALUES = (4, 5, 6)

    # Each run uses a random subset of sightings. Bootstrap sampling makes
    # membership less dependent on any single set of reports. A higher fraction
    # makes runs more similar to the reference, but also takes longer.
    N_RUNS = 12
    BOOTSTRAP_FRACTION = 0.80

    # A sighting must agree with the reference cluster in at least this fraction
    # of the runs in which it was present to be retained as a consensus member.
    CONSENSUS_SUPPORT_THRESHOLD = 0.65
    MIN_CLUSTER_MATCH_JACCARD = 0.05

    # Seed makes the sampled runs reproducible for unchanged data and settings.
    RANDOM_SEED = 333

    # The output paths below are new, separate from the existing DBSCAN files.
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
        YEAR_MIN,
    )


@app.cell
def _(DATA_DIR, YEAR_MIN, mo, np, pl):
    # -------------------------------------------------------------------------
    # LOAD AND PREPARE THE INPUT DATA
    # -------------------------------------------------------------------------
    # This notebook reads the geocoded dataset produced by 04-geocode.py. It
    # keeps source columns, removes rows that cannot be clustered, and makes a
    # stable row ID for tracing Parquet results back to this prepared dataset.

    input_path = DATA_DIR / "ufo_geocoded.parquet"
    if not input_path.is_file():
        raise FileNotFoundError(
            f"Missing {input_path}. Run notebooks/04-geocode.py first."
        )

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
            (pl.col("year") >= YEAR_MIN)
            & pl.col("hour").is_between(0, 23)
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
        .with_row_index("consensus_sid")
    )

    if sightings.is_empty():
        raise ValueError(
            f"No valid geocoded sightings remain for year >= {YEAR_MIN}."
        )

    # A simple equirectangular projection in kilometres, matching 05-waves.py.
    # It is adequate for this US-focused exploratory analysis, not a global map
    # projection.
    mean_latitude_radians = np.deg2rad(sightings["lat"].mean())
    KM_PER_DEGREE_LATITUDE = 111.0
    KM_PER_DEGREE_LONGITUDE = (
        111.0 * np.cos(mean_latitude_radians)
    )
    x_km = sightings["lon"].to_numpy() * KM_PER_DEGREE_LONGITUDE
    y_km = sightings["lat"].to_numpy() * KM_PER_DEGREE_LATITUDE
    t_days = sightings["t_days"].to_numpy()

    mo.md(
        f"""
        ## Prepared input

        - Geocoded input rows: **{raw_sightings.height:,}**
        - Valid sightings from {YEAR_MIN} onward: **{sightings.height:,}**
        - Rows excluded before clustering: **{raw_sightings.height - sightings.height:,}**
        """
    )
    return sightings, t_days, x_km, y_km


@app.cell
def _(DBSCAN, np):
    # -------------------------------------------------------------------------
    # DBSCAN HELPER
    # -------------------------------------------------------------------------
    # DBSCAN uses a three-dimensional feature vector. The third dimension is
    # time multiplied by KM_PER_DAY, so one day contributes that many
    # kilometre-space units. EPS therefore controls neighborhood size in this
    # combined space, just as in 05-waves.py.

    def run_dbscan(x_values, y_values, time_days, eps, km_per_day, min_samples):
        features = np.column_stack(
            [x_values, y_values, time_days * km_per_day]
        )
        labels = DBSCAN(
            eps=eps,
            min_samples=min_samples,
            algorithm="kd_tree",
            n_jobs=-1,
        ).fit_predict(features)
        return labels

    return (run_dbscan,)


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
    REFERENCE_EPS_KM_SPACE,
    REFERENCE_KM_PER_DAY,
    REFERENCE_MIN_SAMPLES,
    itertools,
    linear_sum_assignment,
    math,
    np,
    run_dbscan,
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

    reference_labels = run_dbscan(
        x_km,
        y_km,
        t_days,
        REFERENCE_EPS_KM_SPACE,
        REFERENCE_KM_PER_DAY,
        REFERENCE_MIN_SAMPLES,
    )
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

        run_labels = run_dbscan(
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
def _(
    DATA_DIR,
    SIGHTINGS_OUTPUT,
    SUMMARY_OUTPUT,
    consensus_sightings,
    consensus_summary,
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
    print(f"Saved {sightings_output_path}")
    print(f"Saved {summary_output_path}")
    return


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
    YEAR_MIN,
    consensus_cluster_count,
    consensus_member_count,
    retained_reference_share,
    run_diagnostics_frame,
    sampled_parameters,
):
    # -------------------------------------------------------------------------
    # MLflow TRACKING
    # -------------------------------------------------------------------------
    # Tracking is on by default. A SQLite database stores experiment metadata
    # in <project root>/mlflow.db; MLflow stores artifacts locally as well.
    # The database path is derived from DATA_DIR, so the notebook can be
    # launched from the project root as documented above. Set ENABLE_MLFLOW
    # to False only if you intentionally want a run without tracking.

    import json

    import mlflow

    ENABLE_MLFLOW = True

    if ENABLE_MLFLOW:
        tracking_path = (DATA_DIR.parent / "mlflow.db").resolve()
        tracking_uri = f"sqlite:///{tracking_path.as_posix()}"
        mlflow.set_tracking_uri(tracking_uri)
        mlflow.set_experiment("ufo-dbscan-consensus")

        with mlflow.start_run(run_name="dbscan-consensus-prototype"):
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
            print(f"MLflow run logged to {tracking_uri}")
    return


if __name__ == "__main__":
    app.run()
