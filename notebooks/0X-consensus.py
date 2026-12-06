import marimo

__generated_with = "0.25.2"
app = marimo.App(width="medium")


@app.cell
def _():
    import marimo as mo
    import polars as pl
    import altair as alt
    import numpy as np
    import mlflow
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    from collections import Counter
    from itertools import combinations
    alt.data_transformers.enable("vegafusion")
    return (
        Counter,
        alt,
        combinations,
        connected_components,
        coo_matrix,
        mlflow,
        mo,
        np,
        pl,
    )


@app.cell
def _(mo):
    batch_input = mo.ui.number(
        start=1,
        step=1,
        value=1,
        label="Batch number"
    )

    load_button = mo.ui.run_button(
        label="Load",
        full_width=True
    )

    mo.vstack([
        mo.md("## Batch selection"),
        batch_input,
        load_button
    ])
    return batch_input, load_button


@app.cell
def _(batch_input, load_button, mlflow, mo):
    mo.stop(not load_button.value)

    experiment_name = f"Batch {int(batch_input.value)} 🤝"

    runs = mlflow.search_runs(
        experiment_names=[experiment_name],
        filter_string=(
            "attributes.status = 'FINISHED' "
            "AND tags.purpose = 'consensus'"
        )
    )

    mo.stop(
        runs.empty,
        mo.md("Batch not found")
    )

    print("👍")
    return (runs,)


@app.cell
def _(mlflow, np, pl, runs):
    label_arrays = []
    reference_ids = None

    for _run_id in runs["run_id"]:
        _path = mlflow.artifacts.download_artifacts(
            run_id=_run_id,
            artifact_path="assignments.parquet"
        )

        _df = pl.read_parquet(_path).sort("sid")
        _ids = _df["sid"].to_numpy()
        if reference_ids is None:
            reference_ids = _ids
        else:
            assert np.array_equal(reference_ids, _ids)
        label_arrays.append(
            _df["wave"].to_numpy().astype(np.int32)
        )

    all_labels = np.stack(label_arrays)

    N_RUNS, N_SIGHTINGS = all_labels.shape
    return N_RUNS, N_SIGHTINGS, all_labels, reference_ids


@app.cell
def _(all_labels, np, pl, reference_ids):
    membership_frequency = np.mean(
        all_labels >= 0,
        axis=0
    )

    membership_df = pl.DataFrame({
        "sid": reference_ids,
        "membership_frequency": membership_frequency
    })

    membership_df
    return membership_df, membership_frequency


@app.cell
def _(alt, membership_df):
    alt.Chart(membership_df).mark_bar().encode(
        x=alt.X(
            "membership_frequency:Q",
            bin=alt.Bin(step=0.05),
            title="Membership frequency"
        ),
        y=alt.Y(
            "count():Q",
            title="Number of sightings"
        )
    )
    return


@app.cell
def _(all_labels, np):
    largest_cluster = 0
    total_pairs = 0

    for _labels in all_labels:

        _sizes = np.bincount(
            _labels[_labels >= 0].astype(np.int64)
        )

        if _sizes.size:
            largest_cluster = max(
                largest_cluster,
                int(_sizes.max())
            )

        total_pairs += int(
            np.sum(_sizes * (_sizes - 1) // 2)
        )

    print(f"Largest cluster: {largest_cluster:,}")
    print(f"Total pair operations: {total_pairs:,}")
    return


@app.cell
def _(Counter, all_labels, combinations, np):
    pair_counts = Counter()

    for _labels in all_labels:

        _clustered = np.flatnonzero(_labels >= 0)

        _ordered = _clustered[
            np.argsort(_labels[_clustered])
        ]

        _boundaries = np.flatnonzero(
            np.diff(_labels[_ordered])
        ) + 1

        _clusters = np.split(
            _ordered,
            _boundaries
        )

        for _members in _clusters:

            pair_counts.update(
                combinations(
                    sorted(_members.tolist()),
                    2
                )
            )

    print(f"Unique sighting pairs: {len(pair_counts):,}")
    return (pair_counts,)


@app.cell
def _(N_RUNS, pair_counts, pl, reference_ids):
    association_df = pl.DataFrame(
        [
            (
                int(reference_ids[_i]),
                int(reference_ids[_j]),
                _count,
                _count / N_RUNS
            )
            for (_i, _j), _count in pair_counts.items()
        ],
        schema={
            "sid_a": pl.Int64,
            "sid_b": pl.Int64,
            "count": pl.Int64,
            "association": pl.Float64
        },
        orient="row"
    ).sort("association", descending=True)

    association_df.head(20)
    return


@app.cell
def _(mo):
    threshold_slider = mo.ui.slider(
        start=0.1,
        stop=1.0,
        step=0.05,
        value=0.8,
        label="Minimum co-association",
        show_value=True,
        full_width=True
    )

    core_size_slider = mo.ui.slider(
        start=2,
        stop=20,
        step=1,
        value=3,
        label="Minimum consensus wave size",
        show_value=True,
        full_width=True
    )

    mo.vstack([
        mo.md("## Consensus configuration"),
        threshold_slider,
        core_size_slider
    ])
    return core_size_slider, threshold_slider


@app.cell
def _(
    N_RUNS,
    N_SIGHTINGS,
    connected_components,
    coo_matrix,
    core_size_slider,
    np,
    pair_counts,
    threshold_slider,
):
    THRESHOLD = threshold_slider.value
    MIN_CORE_SIZE = int(core_size_slider.value)

    edges = [
        (_i, _j)
        for (_i, _j), _count in pair_counts.items()
        if _count / N_RUNS >= THRESHOLD
    ]

    rows = [_i for _i, _j in edges]
    cols = [_j for _i, _j in edges]

    graph = coo_matrix(
        (
            np.ones(len(edges), dtype=np.int8),
            (rows, cols)
        ),
        shape=(N_SIGHTINGS, N_SIGHTINGS)
    ).tocsr()

    n_components, consensus_labels = connected_components(
        graph,
        directed=False
    )

    component_sizes = np.bincount(consensus_labels)

    consensus_labels = np.where(
        component_sizes[consensus_labels] >= MIN_CORE_SIZE,
        consensus_labels,
        -1
    )
    return THRESHOLD, consensus_labels


@app.cell
def _(
    N_RUNS,
    N_SIGHTINGS,
    THRESHOLD,
    consensus_labels,
    membership_frequency,
    mo,
    pl,
    reference_ids,
):
    consensus_df = pl.DataFrame({
        "sid": reference_ids,
        "consensus_wave": consensus_labels,
        "membership_frequency": membership_frequency
    })

    stable_sightings = consensus_df.filter(
        pl.col("consensus_wave") >= 0
    )

    consensus_summary = (
        stable_sightings
        .group_by("consensus_wave")
        .agg(
            pl.len().alias("size"),
            pl.col("sid").alias("members"),
            pl.col("membership_frequency")
              .mean()
              .alias("mean_membership")
        )
        .sort("size", descending=True)
    )

    mo.vstack([
        mo.md(f"""
        ## Results

        - Number of runs: {N_RUNS:,}
        - Agreement threshold: {THRESHOLD:.0%}
        - Consensus waves: {consensus_summary.height:,}
        - Stable sightings: {stable_sightings.height:,}
        - ...of all sightings: {stable_sightings.height / N_SIGHTINGS:.2%}
        """),
        mo.ui.table(consensus_summary)
    ])
    return


if __name__ == "__main__":
    app.run()
