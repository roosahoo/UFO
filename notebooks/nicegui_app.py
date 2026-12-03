import json
from html import escape
from pathlib import Path
from urllib.parse import quote

import polars as pl
from nicegui import app, ui


NOTEBOOKS_DIR = Path(__file__).resolve().parent
DATA_DIR = NOTEBOOKS_DIR.parent / "data"
ASSETS_DIR = NOTEBOOKS_DIR / "assets"

CANVA_VIDEO_NAME = (
    "Black and Blue Modern Light Elegant Bold 3D Animation "
    "Illustrative Earth Our Home Planet Presentation.mp4"
)

VIDEO_URL = ""
if ASSETS_DIR.is_dir():
    app.add_static_files("/assets", str(ASSETS_DIR))
    for filename in ("ufo-intro.mp4", CANVA_VIDEO_NAME):
        if (ASSETS_DIR / filename).is_file():
            VIDEO_URL = f"/assets/{quote(filename)}"
            break


STYLES = """
<style>
:root { color-scheme: dark; }

body.body--dark { background: #07090c; color: #fff; }

.nicegui-content {
    isolation: isolate;
    width: min(100%, 1440px);
    margin-inline: auto;
    padding: clamp(18px, 5vw, 72px);
    gap: 28px;
}

.page-video, .page-shade {
    position: fixed;
    inset: 0;
    width: 100%;
    height: 100%;
    pointer-events: none;
}

.page-video { z-index: -2; object-fit: cover; }

.page-shade {
    z-index: -1;
    background:
        linear-gradient(90deg, #03060bac, #03060b26),
        linear-gradient(180deg, #03060b26 24%, #03060bb8 75%);
}

.hero {
    display: grid;
    align-content: center;
    min-height: 52svh;
    width: 100%;
}

.hero h1 {
    margin: 0;
    color: #fff;
    font-size: clamp(3.2rem, 9vw, 8rem);
    font-weight: 850;
    line-height: .96;
    letter-spacing: -.07em;
    text-shadow: 0 8px 36px #000b;
}

.hero p {
    max-width: 35ch;
    margin: 20px 0 0;
    font-size: clamp(1rem, 2vw, 1.3rem);
    text-shadow: 0 2px 12px #000;
}

.nicegui-content .q-card.panel {
    padding: 0;
    border: 0;
    border-radius: 0;
    background: transparent !important;
    box-shadow: none;
}

.nicegui-content .q-card.metric {
    position: relative;
    flex: 1 1 145px;
    min-height: 105px;
    padding: 18px 22px;
    border-left: 1px solid #ffffff85;
    border-top: 1px solid #ffffff52;
    text-shadow: 0 2px 12px #000;
}

.metric::after {
    content: "";
    position: absolute;
    top: 0;
    right: 0;
    width: 24px;
    height: 24px;
    pointer-events: none;
    background: linear-gradient(
        45deg, transparent 47%, #ffffffa6 49%, #ffffffa6 51%, transparent 53%
    );
}

.hud-label, .hud-heading {
    color: #fff;
    font-family: ui-monospace, Consolas, monospace;
    font-weight: 600;
    letter-spacing: .12em;
    text-transform: uppercase;
}

.hud-label { font-size: .73rem; }
.hud-heading { font-size: 1rem; }

.metric-value {
    color: #fff;
    font: 700 clamp(1.7rem, 4vw, 2.8rem) / 1.1 ui-monospace, Consolas, monospace;
    font-variant-numeric: tabular-nums;
}

.globe-panel {
    border-block: 1px solid #ffffff52;
    padding-block: 18px;
}

.earth-frame {
    display: block;
    width: 100%;
    height: clamp(370px, 65vw, 720px);
    border: 0;
    color-scheme: dark;
    background: transparent !important;
}

.nicegui-content .q-table__container {
    border: 1px solid #ffffff3d;
    border-radius: 0;
    background: #070b1070 !important;
    box-shadow: none;
}

.nicegui-content .q-table thead th {
    color: #fff;
    font: 600 .72rem ui-monospace, Consolas, monospace;
    letter-spacing: .08em;
    text-transform: uppercase;
}

@media (prefers-reduced-motion: reduce) {
    .page-video { display: none; }
}
</style>
"""


GLOBE_HTML = """
<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<style>
    :root { color-scheme: dark; }
    html, body, #earth {
        width: 100%;
        height: 100%;
        margin: 0;
        overflow: hidden;
        background: transparent !important;
    }

    #earth { position: relative; z-index: 0; }
    canvas { background: transparent !important; }

    .alien-marker {
        display: grid;
        place-items: center;
        width: 34px;
        height: 34px;
        padding: 0;
        border: 2px solid #fff;
        border-radius: 50%;
        background: #070c15eb;
        box-shadow: 0 0 7px #fff, 0 0 18px #9dcfffbb;
        font: 20px / 1 "Segoe UI Emoji", "Apple Color Emoji", sans-serif;
        cursor: pointer;
        pointer-events: auto;
    }

    .alien-marker.explained { border-color: #9dcfff; }

    .alien-marker:hover,
    .alien-marker:focus-visible,
    .alien-marker[aria-pressed="true"] {
        transform: scale(1.25);
        outline: 2px solid #fff;
        outline-offset: 3px;
    }

    #wave-panel {
        position: absolute;
        z-index: 10;
        right: 12px;
        top: 12px;
        width: min(350px, calc(100% - 24px));
        max-height: calc(100% - 24px);
        box-sizing: border-box;
        overflow: auto;
        padding: 20px;
        border: 1px solid #ffffff99;
        border-top: 3px solid #fff;
        background: #080d16f2;
        color: #fff;
        box-shadow: 0 0 30px #a3ccff35;
        font: 13px ui-monospace, Consolas, monospace;
    }

    #wave-panel[hidden] { display: none; }

    #wave-title {
        margin: 0 36px 14px 0;
        font-size: 21px;
        letter-spacing: .12em;
    }

    #close-panel {
        position: absolute;
        right: 10px;
        top: 9px;
        width: 33px;
        height: 33px;
        border: 1px solid #ffffff88;
        background: transparent;
        color: #fff;
        font-size: 20px;
        cursor: pointer;
    }

    #wave-details { margin: 0; }

    .detail-row {
        display: grid;
        grid-template-columns: minmax(0, .9fr) minmax(0, 1fr);
        gap: 12px;
        padding: 8px 0;
        border-top: 1px solid #ffffff2b;
    }

    .detail-row dt {
        color: #c3d0de;
        text-transform: uppercase;
        font-size: 11px;
        letter-spacing: .07em;
    }

    .detail-row dd { margin: 0; overflow-wrap: anywhere; }

    #message {
        position: absolute;
        inset: 0;
        display: grid;
        place-items: center;
        padding: 16px;
        color: white;
        font: 16px system-ui, sans-serif;
        text-align: center;
        pointer-events: none;
    }

    @media (max-width: 620px) {
        #wave-panel {
            top: auto;
            bottom: 8px;
            right: 8px;
            width: calc(100% - 16px);
            max-height: 55%;
        }
    }
</style>
</head>
<body>
<div id="earth"></div>
<div id="message" aria-live="polite"></div>

<section id="wave-panel" aria-labelledby="wave-title" hidden>
    <button id="close-panel" type="button" aria-label="Close wave details">×</button>
    <h2 id="wave-title"></h2>
    <dl id="wave-details"></dl>
</section>

<script src="https://cdn.jsdelivr.net/npm/globe.gl@2.33.1/dist/globe.gl.min.js"></script>
<script>
    const data = __GLOBE_DATA__;
    const container = document.getElementById('earth');
    const panel = document.getElementById('wave-panel');
    const title = document.getElementById('wave-title');
    const details = document.getElementById('wave-details');
    const closeButton = document.getElementById('close-panel');
    const message = document.getElementById('message');
    const reducedMotion = matchMedia('(prefers-reduced-motion: reduce)').matches;
    let selectedMarker = null;

    try {
        if (typeof Globe !== 'function') {
            throw new Error('The Globe.GL script did not load from the CDN.');
        }

        const globe = Globe({ animateIn: false })(container)
            .backgroundColor('rgba(0,0,0,0)')
            .globeImageUrl(
                'https://unpkg.com/three-globe/example/img/earth-blue-marble.jpg'
            )
            .atmosphereColor('#91c5ff')
            .atmosphereAltitude(0.13);

        globe.pointOfView({ lat: data.lat, lng: data.lng, altitude: 2.0 });

        const controls = globe.controls();
        controls.autoRotate = !reducedMotion;
        controls.autoRotateSpeed = 0.42;
        controls.enablePan = false;

        controls.addEventListener('start', () => {
            controls.autoRotate = false;
        });

        function openDetails(marker, button) {
            controls.autoRotate = false;
            if (selectedMarker) selectedMarker.setAttribute('aria-pressed', 'false');

            selectedMarker = button;
            button.setAttribute('aria-pressed', 'true');
            title.textContent = `WAVE ${marker.wave}`;
            details.replaceChildren();

            for (const [label, value] of marker.details) {
                const row = document.createElement('div');
                row.className = 'detail-row';

                const term = document.createElement('dt');
                term.textContent = label;
                const description = document.createElement('dd');
                description.textContent = value;

                row.append(term, description);
                details.append(row);
            }

            panel.hidden = false;
            closeButton.focus({ preventScroll: true });
        }

        function closeDetails() {
            panel.hidden = true;

            if (selectedMarker) {
                selectedMarker.setAttribute('aria-pressed', 'false');
                selectedMarker.focus({ preventScroll: true });
            }

            selectedMarker = null;
            controls.autoRotate = !reducedMotion;
        }

        globe
            .htmlAltitude(0.015)
            .htmlElement(marker => {
                const anchor = document.createElement('div');
                const button = document.createElement('button');
                button.type = 'button';
                button.className = marker.unexplained
                    ? 'alien-marker'
                    : 'alien-marker explained';
                button.textContent = '👽';
                button.title = `Wave ${marker.wave} · ${marker.reports} reports`;
                button.setAttribute('aria-label', button.title);
                button.setAttribute('aria-pressed', 'false');

                button.addEventListener('pointerdown', event => event.stopPropagation());
                button.addEventListener('click', event => {
                    event.stopPropagation();
                    openDetails(marker, button);
                });

                anchor.append(button);
                return anchor;
            })
            .htmlElementsData(data.markers);

        closeButton.addEventListener('click', closeDetails);
        document.addEventListener('keydown', event => {
            if (event.key === 'Escape' && !panel.hidden) closeDetails();
        });

        const resize = () => {
            globe.width(container.clientWidth).height(container.clientHeight);
        };
        resize();
        window.addEventListener('resize', resize);
    } catch (error) {
        console.error('Wave globe failed:', error);
        message.textContent = `Globe error: ${error.message}`;
    }
</script>
</body>
</html>
"""


DETAIL_FIELDS = [
    ("n", "Reports"),
    ("explanation", "Explanation"),
    ("start", "Started"),
    ("end", "Ended"),
    ("span_km", "Span (km)"),
    ("top_shape", "Most common shape"),
    ("shape_share", "Shape agreement"),
    ("text_z_lsa", "Text similarity z-score"),
    ("track_rho", "Track correlation"),
    ("mover_score", "Mover score"),
    ("top_terms", "Typical words"),
    ("lat", "Latitude"),
    ("lon", "Longitude"),
]


def show_hero():
    video = ""
    if VIDEO_URL:
        video = f"""
            <video class="page-video" autoplay muted loop playsinline
                   aria-hidden="true">
                <source src="{VIDEO_URL}" type="video/mp4">
            </video>
        """

    ui.html(
        f"""
        {video}
        <div class="page-shade" aria-hidden="true"></div>
        <header class="hero">
            <h1>UFO Spotter</h1>
            <p>Explore where UFO reports cluster across the United States.</p>
        </header>
        """,
        sanitize=False,
    ).classes("w-full")


def metric(label, value):
    with ui.card().classes("panel metric"):
        ui.label(label).classes("hud-label")
        ui.label(value).classes("metric-value")


def show_globe(points):
    markers = []
    for row in points.iter_rows(named=True):
        wave_details = []

        for field, label in DETAIL_FIELDS:
            value = row.get(field)
            if value is None:
                continue

            if field == "shape_share":
                display = f"{value:.0%}"
            elif field == "explanation":
                display = str(value).replace("_", " ")
            elif isinstance(value, float):
                display = f"{value:.3f}".rstrip("0").rstrip(".")
            else:
                display = str(value)

            wave_details.append([label, display])

        markers.append(
            {
                "lat": float(row["lat"]),
                "lng": float(row["lon"]),
                "wave": int(row["wave"]),
                "reports": int(row["n"]),
                "unexplained": row["explanation"] == "unexplained",
                "details": wave_details,
            }
        )

    globe_data = {
        "markers": markers,
        "lat": float(points["lat"].median()),
        "lng": float(points["lon"].median()),
    }
    encoded_data = json.dumps(globe_data).replace("<", "\\u003c")
    frame_html = GLOBE_HTML.replace("__GLOBE_DATA__", encoded_data)

    with ui.column().classes("globe-panel w-full"):
        ui.label("Wave globe").classes("hud-heading")
        ui.label(
            "Click an alien to inspect a wave · Drag to rotate · Scroll to zoom"
        ).classes("text-sm text-slate-200")

        with ui.row().classes("gap-4"):
            ui.label("👽 White ring · Unexplained").style("color: #ffffff")
            ui.label("👽 Blue ring · Likely explanation").style("color: #9dcfff")

        ui.html(
            f'<iframe class="earth-frame" title="Interactive Earth wave map" '
            f'sandbox="allow-scripts" srcdoc="{escape(frame_html, quote=True)}">'
            f"</iframe>",
            sanitize=False,
        ).classes("w-full")


def add_reporting_button():
    def open_report():
        with ui.dialog() as dialog, ui.card().classes("w-full").style(
            "max-width:720px; max-height:88vh; overflow-y:auto; "
            "background:#080d16; color:white; border:1px solid #ffffff80; "
            "border-top:3px solid white; border-radius:0;"
        ):
            with ui.row().classes("w-full items-center justify-between"):
                ui.label("Report a sighting").classes("hud-heading")
                ui.button(icon="close", on_click=dialog.close).props(
                    'flat round aria-label="Close sighting form"'
                )

            if (ASSETS_DIR / "ufo-trailer.mp4").is_file():
                ui.html(
                    """
                    <video autoplay muted playsinline controls
                           aria-label="UFO Spotter reporting introduction"
                           style="display:block; width:100%; max-height:240px;">
                        <source src="/assets/ufo-trailer.mp4" type="video/mp4">
                    </video>
                    """,
                    sanitize=False,
                ).classes("w-full")

            with ui.row().classes("w-full gap-4"):
                sighting_date = ui.input("Date").props(
                    "outlined stack-label type=date"
                ).classes("grow")
                sighting_time = ui.input("Local time (optional)").props(
                    "outlined stack-label type=time"
                ).classes("grow")

            location = ui.input(
                "Location (city and state or country)"
            ).props("outlined").classes("w-full")

            with ui.row().classes("w-full gap-4"):
                shape = ui.select(
                    [
                        "Light", "Circle", "Sphere", "Triangle", "Disk",
                        "Oval", "Cigar", "Formation", "Other", "Unknown",
                    ],
                    label="Shape",
                ).props("outlined").classes("grow")
                duration = ui.input(
                    "Duration (optional)", placeholder="e.g. 30 seconds"
                ).props("outlined").classes("grow")

            description = ui.textarea(
                "What did you see?",
                placeholder="Describe the colors, movement, and direction.",
            ).props("outlined").classes("w-full")

            draft = ui.textarea("Report draft").props(
                "outlined readonly autogrow"
            ).classes("w-full")
            draft.set_visibility(False)

            def prepare_draft():
                place = (location.value or "").strip()
                notes = (description.value or "").strip()
                if not sighting_date.value or not place or not shape.value or not notes:
                    draft.set_visibility(False)
                    ui.notify(
                        "Fill in the date, location, shape, and description.",
                        type="warning",
                    )
                    return

                lines = [f"Date: {sighting_date.value}"]
                if sighting_time.value:
                    lines.append(f"Local time: {sighting_time.value}")

                lines.extend([f"Location: {place}", f"Shape: {shape.value}"])
                length = (duration.value or "").strip()
                if length:
                    lines.append(f"Duration: {length}")

                lines.extend(["", "Description:", notes])
                draft.set_value("\n".join(lines))
                draft.set_visibility(True)

            with ui.row().classes("w-full items-center gap-4"):
                ui.button("Prepare report draft", on_click=prepare_draft).props(
                    "outline no-caps"
                )
                ui.link(
                    "Open official report form ↗",
                    "https://nuforc.org/reportform/",
                    new_tab=True,
                ).classes("text-white underline")

        dialog.on("hide", dialog.delete)
        dialog.open()

    ui.button(
        "Report a sighting", icon="visibility", on_click=open_report
    ).props("outline no-caps")


@ui.page("/")
def dashboard():
    ui.dark_mode().enable()
    ui.colors(primary="#ffffff")
    ui.add_head_html(STYLES)
    show_hero()
    add_reporting_button()

    sightings_file = DATA_DIR / "sightings_waves.parquet"
    scores_file = DATA_DIR / "wave_scores.parquet"
    missing = [
        path.name
        for path in (sightings_file, scores_file)
        if not path.is_file()
    ]

    if missing:
        ui.label("Missing data files: " + ", ".join(missing)).classes("text-red-300")
        return

    sightings = pl.read_parquet(sightings_file)
    scores = pl.read_parquet(scores_file)
    states = sorted(sightings["state"].drop_nulls().unique().to_list())

    if not states or sightings["year"].drop_nulls().is_empty():
        ui.label("No sighting data available.")
        return

    first_year = int(sightings["year"].min())
    last_year = int(sightings["year"].max())
    default_state = "AZ" if "AZ" in states else states[0]

    with ui.card().classes("panel w-full"):
        ui.label("Explore a region").classes("hud-heading")

        with ui.row().classes("w-full items-center gap-4"):
            state = ui.select(
                states, value=default_state, label="State"
            ).classes("w-28")
            start = ui.number(
                "From year", value=first_year, min=first_year,
                max=last_year, step=1,
            ).classes("w-28")
            end = ui.number(
                "To year", value=last_year, min=first_year,
                max=last_year, step=1,
            ).classes("w-28")
            min_reports = ui.number(
                "Min. reports per wave", value=5, min=1, step=1
            ).classes("w-44")
            unexplained = ui.checkbox("Show only unexplained waves")

        ui.button("Apply filters", on_click=lambda: results.refresh()).props(
            "outline no-caps"
        )

    @ui.refreshable
    def results():
        if (
            start.value is None
            or end.value is None
            or not first_year <= start.value <= end.value <= last_year
            or start.value != int(start.value)
            or end.value != int(end.value)
        ):
            ui.label(
                f"Choose whole years between {first_year} and {last_year}."
            ).classes("text-amber-300")
            return

        if (
            min_reports.value is None
            or min_reports.value < 1
            or min_reports.value != int(min_reports.value)
        ):
            ui.label("Enter a whole number of at least one report.").classes(
                "text-amber-300"
            )
            return

        years = (int(start.value), int(end.value))
        region = sightings.filter(
            (pl.col("state") == state.value)
            & pl.col("year").is_between(*years)
        )
        wave_ids = region.filter(pl.col("wave") >= 0)["wave"].unique().to_list()
        waves = scores.filter(
            pl.col("wave").is_in(wave_ids)
            & (pl.col("n") >= int(min_reports.value))
            & pl.col("start").dt.year().is_between(*years)
        )

        if unexplained.value:
            waves = waves.filter(pl.col("explanation") == "unexplained")

        waves = waves.with_columns(
            pl.when(pl.col("mover_score").is_finite())
            .then(pl.col("mover_score"))
            .otherwise(None)
            .alias("mover_score")
        ).sort("mover_score", descending=True, nulls_last=True)

        with ui.row().classes("w-full gap-4"):
            metric("State", state.value)
            metric("Sightings", f"{region.height:,}")
            metric("Candidate waves", f"{waves.height:,}")

        if waves.is_empty():
            ui.label("No waves match these filters.").classes("text-slate-200")
            return

        points = waves.filter(
            pl.col("lat").is_between(-90, 90)
            & pl.col("lon").is_between(-180, 180)
        )
        if not points.is_empty():
            show_globe(points)

        ui.label("Candidate waves").classes("hud-heading")
        ui.label(
            "Waves group reports that are close in space and time. "
            "The mover score is a heuristic, not a probability."
        ).classes("text-slate-200")

        columns = [
            {"name": key, "label": label, "field": key, "sortable": True}
            for key, label in [
                ("wave", "Wave"),
                ("n", "Reports"),
                ("start", "Started"),
                ("top_shape", "Shape"),
                ("explanation", "Explanation"),
                ("mover_score", "Mover score"),
            ]
        ]
        rows = waves.select(
            "wave",
            "n",
            pl.col("start").cast(pl.String),
            "top_shape",
            "explanation",
            pl.col("mover_score").round(3),
        ).to_dicts()

        ui.table(
            columns=columns,
            rows=rows,
            row_key="wave",
            pagination=10,
        ).classes("w-full")

    results()


if __name__ == "__main__":
    ui.run(
        title="UFO Spotter",
        host="127.0.0.1",
        port=8080,
        reload=False,
    )