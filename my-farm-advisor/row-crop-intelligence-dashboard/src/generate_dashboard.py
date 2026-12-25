"""Generate an interactive grower-level row crop dashboard."""

import argparse
from generate_insights import generate_insights
import html
import json
from pathlib import Path

import pandas as pd
import geopandas as gpd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots


GREEN = "#36765B"
BLUE = "#5299C7"
ORANGE = "#D89545"
RED = "#BD665B"

PALETTE = [
    GREEN, BLUE, ORANGE, RED, "#8274B4"
]


def style(fig):
    """Apply consistent chart formatting."""

    fig.update_layout(
        template="plotly_white",
        font=dict(
            family="Arial",
            size=12,
            color="#263D35"
        ),
        margin=dict(l=45, r=30, t=65, b=45),
        paper_bgcolor="white",
        plot_bgcolor="white",
        legend=dict(
            orientation="h",
            y=-0.15
        ),
        hoverlabel=dict(bgcolor="white")
    )

    fig.update_layout(legend_title_text="")
    fig.update_xaxes(automargin=True)
    fig.update_yaxes(automargin=True)

    return fig


def chart_html(fig):
    return style(fig).to_html(
        full_html=False,
        include_plotlyjs=False,
        config={
            "responsive": True,
            "displaylogo": False
        }
    )


def load_data(data_dir):

    summary = pd.read_csv(
        data_dir / "integrated_field_summary.csv"
    )

    weather = pd.read_csv(
        data_dir / "daily_weather.csv"
    )

    boundaries = gpd.read_file(
        data_dir / "field_boundaries.geojson"
    ).to_crs("EPSG:4326")

    weather["date"] = pd.to_datetime(
        weather["date"]
    )

    summary["heavy_rain_exposure_pct"] = (
        100 * summary["heavy_rain_days"]
        / summary["season_days"].replace(0, float("nan"))
    )

    return summary, weather, boundaries


def create_field_map(boundaries, summary):
    """Display field boundaries with latest observed peak NDVI."""

    import math

    latest = (
        summary.dropna(subset=["year"])
        .sort_values("year")
        .drop_duplicates("field_id", keep="last")
    )

    columns = [
        "field_id",
        "year",
        "dominant_crop",
        "observed_peak_ndvi",
        "mean_observed_ndvi",
        "total_precip_mm"
    ]

    mapped = boundaries.to_crs("EPSG:4326").merge(
        latest[columns],
        on="field_id",
        how="left",
        validate="many_to_one"
    )

    geojson = json.loads(mapped.to_json())

    minx, miny, maxx, maxy = mapped.total_bounds

    center = {
        "lat": (miny + maxy) / 2,
        "lon": (minx + maxx) / 2
    }

    span = max(maxx - minx, maxy - miny, 0.001)
    zoom = max(1, min(15, math.log2(360 / span) - 2))

    available = mapped[
        mapped["observed_peak_ndvi"].notna()
    ]

    missing = mapped[
        mapped["observed_peak_ndvi"].isna()
    ]

    fig = go.Figure()

    if not available.empty:

        fig.add_trace(go.Choroplethmap(
            geojson=geojson,
            locations=available["field_id"],
            featureidkey="properties.field_id",
            z=available["observed_peak_ndvi"],
            zmin=-1,
            zmax=1,
            colorscale=[
                [0, "#B85B47"],
                [0.5, "#E4CC77"],
                [1, "#36765B"]
            ],
            colorbar=dict(title="Peak NDVI"),
            marker=dict(
                opacity=0.8,
                line=dict(width=2, color="white")
            ),
            customdata=available[[
                "area_acres",
                "farm",
                "year",
                "dominant_crop",
                "mean_observed_ndvi",
                "total_precip_mm"
            ]].to_numpy(),
            hovertemplate=(
                "<b>%{location}</b><br>"
                "Farm: %{customdata[1]}<br>"
                "Area: %{customdata[0]:.1f} acres<br>"
                "Season: %{customdata[2]:.0f}<br>"
                "Dominant crop: %{customdata[3]}<br>"
                "Peak NDVI: %{z:.3f}<br>"
                "Mean NDVI: %{customdata[4]:.3f}<br>"
                "Rainfall: %{customdata[5]:.1f} mm"
                "<extra></extra>"
            ),
            name="Observed peak NDVI"
        ))

    if not missing.empty:

        fig.add_trace(go.Choroplethmap(
            geojson=geojson,
            locations=missing["field_id"],
            featureidkey="properties.field_id",
            z=[0] * len(missing),
            zmin=0,
            zmax=1,
            colorscale=[
                [0, "#B5B5B5"],
                [1, "#B5B5B5"]
            ],
            showscale=False,
            marker=dict(
                opacity=0.7,
                line=dict(width=2, color="white")
            ),
            hovertemplate=(
                "<b>%{location}</b><br>"
                "NDVI unavailable"
                "<extra></extra>"
            ),
            name="NDVI unavailable"
        ))

    fig.update_layout(
        title="Field intelligence - latest available season",
        map=dict(
            style="open-street-map",
            center=center,
            zoom=zoom
        ),
        height=500
    )

    return fig


def create_ndvi_chart(summary):

    df = summary.sort_values("year").melt(
        id_vars=["field_id", "year"],
        value_vars=[
            "observed_peak_ndvi",
            "mean_observed_ndvi"
        ],
        var_name="metric",
        value_name="NDVI"
    )

    df["metric"] = df["metric"].map({
        "observed_peak_ndvi": "Observed peak NDVI",
        "mean_observed_ndvi": "Mean observed NDVI"
    })

    fig = px.line(
        df,
        x="year",
        y="NDVI",
        color="metric",
        line_dash="field_id",
        markers=True,
        color_discrete_sequence=[GREEN, BLUE],
        title="Vegetation performance across seasons"
    )

    fig.update_yaxes(range=[0, 1])

    fig.update_xaxes(dtick=1)

    return fig


def create_rainfall_chart(summary):

    fig = px.bar(
        summary,
        x="year",
        y="total_precip_mm",
        color="field_id",
        barmode="group",
        color_discrete_sequence=PALETTE,
        title="Growing-season rainfall",
        labels={
            "total_precip_mm": "Rainfall (mm)",
            "year": "Season"
        }
    )

    fig.update_xaxes(dtick=1)

    return fig


def create_relationship_chart(summary):

    fig = px.scatter(
        summary,
        x="total_precip_mm",
        y="observed_peak_ndvi",
        color="dominant_crop",
        symbol="field_id",
        text="year",
        hover_data=[
            "longest_dry_spell_days",
            "usable_ndvi",
            "max_ndvi_gap_days"
        ],
        color_discrete_sequence=PALETTE,
        title="Rainfall versus observed peak NDVI",
        labels={
            "total_precip_mm": "Seasonal rainfall (mm)",
            "observed_peak_ndvi": "Observed peak NDVI"
        }
    )

    fig.update_traces(
        marker=dict(size=13),
        textposition="top center"
    )

    return fig


def create_weather_chart(weather):

    monthly = (
        weather.groupby([
            "field_id",
            pd.Grouper(key="date", freq="MS")
        ])
        .agg(
            rainfall=(
                "PRECTOTCORR",
                lambda x: x.sum(min_count=1)
            ),
            temperature=("T2M", "mean")
        )
        .reset_index()
    )

    fig = make_subplots(
        specs=[[{"secondary_y": True}]]
    )

    for field_id, df in monthly.groupby("field_id"):

        fig.add_trace(
            go.Bar(
                x=df["date"],
                y=df["rainfall"],
                name=f"{field_id} rainfall",
                marker_color=BLUE,
                opacity=0.65
            ),
            secondary_y=False
        )

        fig.add_trace(
            go.Scatter(
                x=df["date"],
                y=df["temperature"],
                name=f"{field_id} temperature",
                line=dict(color=ORANGE, width=2)
            ),
            secondary_y=True
        )

    fig.update_layout(
        title="Monthly weather and climate variability",
        height=440,
        barmode="group"
    )

    fig.update_yaxes(
        title_text="Rainfall (mm)",
        secondary_y=False
    )

    fig.update_yaxes(
        title_text="Temperature (°C)",
        secondary_y=True
    )

    fig.update_xaxes(
        rangeslider_visible=True
    )

    return fig


def create_stress_chart(summary):

    df = summary.melt(
        id_vars=["year", "field_id"],
        value_vars=[
            "heat_days",
            "longest_dry_spell_days",
            "heavy_rain_days"
        ],
        var_name="metric",
        value_name="days"
    )

    df["metric"] = df["metric"].map({
        "heat_days": "Heat days",
        "longest_dry_spell_days": "Longest dry spell",
        "heavy_rain_days": "Heavy-rain days"
    })

    fig = px.bar(
        df,
        x="year",
        y="days",
        color="metric",
        pattern_shape="field_id",
        barmode="group",
        color_discrete_sequence=[RED, ORANGE, BLUE],
        title="Environmental stress indicators"
    )

    fig.update_xaxes(dtick=1)

    return fig


def create_sustainability_chart(summary):

    fig = px.bar(
        summary,
        x="year",
        y="heavy_rain_exposure_pct",
        color="field_id",
        barmode="group",
        color_discrete_sequence=PALETTE,
        title="Heavy-rain exposure indicator",
        labels={
            "heavy_rain_exposure_pct":
                "Heavy-rain exposure (%)"
        }
    )

    fig.update_xaxes(dtick=1)

    return fig


def create_quality_chart(summary):

    df = summary.melt(
        id_vars=["year", "field_id"],
        value_vars=[
            "usable_ndvi",
            "rejected_ndvi"
        ],
        var_name="quality",
        value_name="observations"
    )

    fig = px.bar(
        df,
        x="year",
        y="observations",
        color="quality",
        pattern_shape="field_id",
        barmode="stack",
        color_discrete_sequence=[GREEN, RED],
        title="Satellite observation quality"
    )

    fig.update_xaxes(dtick=1)

    return fig


def create_crop_chart(summary):

    fig = px.bar(
        summary,
        x="year",
        y="dominant_crop_pct",
        color="dominant_crop",
        pattern_shape="field_id",
        barmode="group",
        color_discrete_sequence=PALETTE,
        title="Dominant crop share by season",
        labels={
            "dominant_crop_pct": "Dominant crop (%)"
        }
    )

    fig.update_yaxes(range=[0, 100])
    fig.update_xaxes(dtick=1)

    return fig


def kpi(label, value, note=""):

    return f"""
    <div class="kpi">
        <div class="label">{html.escape(label)}</div>
        <div class="value">{html.escape(str(value))}</div>
        <div class="note">{html.escape(note)}</div>
    </div>
    """


from generate_soil_charts import (
    create_soil_figures,
    create_soil_cards,
    create_soil_table,
    create_soil_insights,
)


def generate_dashboard(data_dir, output):

    summary, weather, boundaries = load_data(data_dir)

    valid = summary.dropna(subset=["year"]).copy()

    if valid.empty:
        raise ValueError("No seasonal metrics available.")

    valid["year"] = valid["year"].astype(int)

    latest_year = int(valid["year"].max())

    latest = valid[valid["year"] == latest_year]

    first_year = int(valid["year"].min())

    acres = boundaries["area_acres"].sum()

    fields = boundaries["field_id"].nunique()

    grower = str(summary["grower"].iloc[0])

    usability = (
        100 * latest["usable_ndvi"].sum()
        / latest["ndvi_observations"].sum()
        if latest["ndvi_observations"].sum() > 0
        else float("nan")
    )

    cards = "".join([
        kpi("Registered fields", fields),
        kpi("Total acreage", f"{acres:,.2f}", "Acres"),
        kpi("Seasons analysed", valid["year"].nunique()),
        kpi(
            "Mean field peak NDVI",
            f"{latest['observed_peak_ndvi'].mean():.3f}",
            str(latest_year)
        ),
        kpi(
            "Mean field rainfall",
            f"{latest['total_precip_mm'].mean():.1f} mm",
            str(latest_year)
        ),
        kpi(
            "Usable NDVI observations",
            f"{usability:.1f}%",
            str(latest_year)
        )
    ])

    figures = [
        create_field_map(boundaries, valid),
        create_ndvi_chart(valid),
        create_rainfall_chart(valid),
        create_relationship_chart(valid),
        create_weather_chart(weather),
        create_stress_chart(valid),
        create_sustainability_chart(valid),
        create_quality_chart(valid),
        create_crop_chart(valid)
    ]

    soil_section = ""
    soil_insights = ""

    soil_path = data_dir / "soilgrids_field_summary.csv"
    profile_path = data_dir / "soilgrids_depth_profile.csv"

    if soil_path.exists() and profile_path.exists():

        soil = pd.read_csv(soil_path)
        profile = pd.read_csv(profile_path)

        if not soil.empty and not profile.empty:

            soil_figures = create_soil_figures(profile)

            figures.extend(soil_figures)

            soil_charts = "".join(
                '<div class="panel">' + chart_html(fig) + '</div>'
                for fig in soil_figures
            )

            soil_cards = create_soil_cards(soil, kpi)

            soil_table_html = create_soil_table(soil)

            soil_insights = (
                '<div class="panel">'
                '<h3>Soil-specific decision support</h3>'
                + create_soil_insights(soil, profile)
                + '</div>'
            )

            soil_section = (
                '<h3>SoilGrids field characteristics</h3>'
                '<p>Modelled soil estimates for the upper 30 cm. '
                'Native source resolution: 250 metres.</p>'
                '<div style="display:grid;'
                'grid-template-columns:repeat(auto-fit,minmax(180px,1fr));'
                'gap:16px;margin-bottom:20px">'
                + soil_cards
                + '</div>'
                '<div class="chart-grid">'
                + soil_charts
                + '</div>'
                '<div class="panel table-container">'
                '<h3>Field-level soil summary (0–30 cm)</h3>'
                + soil_table_html
                + '</div>'
                '<div class="panel">'
                '<h3>Soil methodology and limitations</h3>'
                '<p>Raster values are weighted by their intersection '
                'area with each field polygon. Depth summaries use '
                'layer thicknesses of 5, 10 and 15 cm.</p>'
                '<p>SoilGrids estimates are static model predictions, '
                'not annual measurements or laboratory results. '
                'Full raster coverage does not imply prediction accuracy. '
                'The pH summary is a descriptive weighted average. '
                'Organic carbon is concentration, not carbon stock.</p>'
                '</div>'
            )

    charts = [chart_html(f) for f in figures[:9]]

    insights = generate_insights(valid)

    table_cols = [
        "field_id",
        "year",
        "dominant_crop",
        "total_precip_mm",
        "observed_peak_ndvi",
        "mean_observed_ndvi",
        "longest_dry_spell_days",
        "heavy_rain_exposure_pct",
        "ndvi_usable_pct"
    ]

    table = valid[table_cols].round(3).rename(columns={
        "field_id": "Field ID",
        "year": "Season",
        "dominant_crop": "Dominant crop",
        "total_precip_mm": "Rainfall (mm)",
        "observed_peak_ndvi": "Peak NDVI",
        "mean_observed_ndvi": "Mean NDVI",
        "longest_dry_spell_days": "Dry spell (days)",
        "heavy_rain_exposure_pct": "Heavy-rain exposure (%)",
        "ndvi_usable_pct": "Usable NDVI (%)"
    }).to_html(
        index=False,
        classes="data-table",
        border=0
    )

    soil_columns = [
        c for c in valid.columns
        if c.startswith("soil_component_median_")
    ]

    if soil_columns and valid[soil_columns].notna().any().any():
        soil_table = (
            valid[["field_id"] + soil_columns]
            .drop_duplicates()
            .round(2)
            .to_html(index=False, border=0)
        )
        soil_note = (
            "<p>Descriptive SSURGO component medians; "
            "not area-weighted field estimates.</p>"
            + soil_table
        )
    else:
        soil_note = (
            "<p>SSURGO soil attributes are unavailable. "
            "No missing SSURGO values have been imputed. "
            "Heavy-rain exposure is provided as a "
            "weather-based sustainability proxy.</p>"
        )

    # Embed Plotly JavaScript once for offline rendering.
    from plotly.offline import get_plotlyjs

    plotly_js = get_plotlyjs()

    document = f"""
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport"
      content="width=device-width, initial-scale=1">
<title>Row Crop Intelligence Dashboard</title>

<script>{plotly_js}</script>

<style>
* {{ box-sizing: border-box; }}

body {{
    margin: 0;
    background: #F1F5F2;
    color: #263D35;
    font-family: Arial, sans-serif;
}}

header {{
    background: #244B3D;
    color: white;
    padding: 36px;
}}

header h1 {{
    margin: 0 0 12px;
    font-size: 32px;
}}

header p {{
    margin: 6px 0;
    color: #DCE9DF;
}}

main {{
    max-width: 1500px;
    margin: auto;
    padding: 24px;
}}

.kpi-grid {{
    display: grid;
    grid-template-columns: repeat(3, 1fr);
    gap: 16px;
}}

.kpi, .panel {{
    background: white;
    border-radius: 12px;
    padding: 20px;
    border: 1px solid #DDE6E0;
}}

.label {{
    font-size: 13px;
    color: #60736A;
}}

.value {{
    font-size: 30px;
    font-weight: bold;
    color: #36765B;
    margin: 10px 0;
}}

.note {{
    font-size: 12px;
    color: #718078;
}}

.chart-grid {{
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 18px;
}}

.panel {{
    margin-bottom: 18px;
    min-width: 0;
}}

h2 {{
    margin-top: 32px;
    font-size: 23px;
}}

.warning {{
    background: #FFF7E6;
    border-left: 4px solid #D89545;
    padding: 18px;
    line-height: 1.6;
}}

.table-container {{
    overflow-x: auto;
}}

table {{
    width: 100%;
    border-collapse: collapse;
    font-size: 13px;
}}

th, td {{
    padding: 12px;
    border-bottom: 1px solid #E1E8E3;
    text-align: left;
}}

th {{
    background: #244B3D;
    color: white;
}}

footer {{
    padding: 24px;
    text-align: center;
    color: #60736A;
    font-size: 12px;
}}

@media(max-width: 800px) {{
    .chart-grid {{
        grid-template-columns: 1fr;
    }}
    .kpi-grid {{
        grid-template-columns: repeat(2, 1fr);
    }}
    main {{ padding: 12px; }}
}}

nav {{
    position: sticky;
    top: 0;
    z-index: 1000;
    display: flex;
    flex-wrap: wrap;
    gap: 22px;
    background: white;
    padding: 16px 30px;
    border-bottom: 1px solid #DDE6E0;
}}

nav a {{
    color: #36765B;
    text-decoration: none;
    font-weight: bold;
    font-size: 13px;
}}

nav a:hover {{
    text-decoration: underline;
}}

h2 {{
    scroll-margin-top: 100px;
}}

.insight-grid {{
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 16px;
}}

.insight-card {{
    background: #F7FAF8;
    border: 1px solid #DDE6E0;
    border-top: 4px solid #36765B;
    border-radius: 10px;
    padding: 18px;
    line-height: 1.5;
}}

.insight-card h3 {{
    font-size: 15px;
    margin-top: 0;
}}

.insight-value {{
    font-size: 28px;
    font-weight: bold;
    color: #36765B;
}}

.insight-card p {{
    font-size: 13px;
}}

@media(max-width: 800px) {{
    .insight-grid {{
        grid-template-columns: 1fr;
    }}
}}

</style>
</head>

<body>

<header>
<h1>Row Crop Intelligence Dashboard</h1>
<p>Grower: {html.escape(grower)}</p>
<p>{first_year}–{latest_year} |
Crop performance, weather and sustainability</p>
</header>
<nav>
<a href="#overview">Overview</a>
<a href="#map">Field map</a>
<a href="#vegetation">Vegetation</a>
<a href="#weather">Weather</a>
<a href="#sustainability">Sustainability</a>
<a href="#insights">Insights</a>
<a href="#data">Data</a>
<a href="#sources">Sources</a>
</nav>

<main>

<h2 id="overview">Executive overview</h2>

<div class="kpi-grid">{cards}</div>

<h2 id="map">01. Geospatial field intelligence</h2>

<div class="panel">{charts[0]}</div>

<h2 id="vegetation">02. Crop and vegetation performance</h2>

<div class="chart-grid">
    <div class="panel">{charts[1]}</div>
    <div class="panel">{charts[3]}</div>
    <div class="panel">{charts[8]}</div>
    <div class="panel">{charts[7]}</div>
</div>

<h2 id="weather">03. Weather and environmental intelligence</h2>

<div class="panel">{charts[4]}</div>

<div class="chart-grid">
    <div class="panel">{charts[2]}</div>
    <div class="panel">{charts[5]}</div>
</div>

<h2 id="sustainability">04. Soil and sustainability</h2>

<div class="panel">{charts[6]}</div>

<div class="panel">
<h3>Indicator methodology</h3>

<p>Heavy-rain exposure (%) =
100 × heavy-rain days / growing-season days.</p>

<p>This indicator describes the frequency of
heavy-rain events and potential runoff exposure.
It does not measure actual erosion, runoff,
soil organic matter or soil health.</p>

<p>A heavy-rain day is defined as daily rainfall of at least 25 mm, consistent with Assignment 3. This is an analytical threshold, not a universal erosion or crop damage threshold.</p>

<h3>SSURGO soil data availability</h3>

<div class="warning">{soil_note}</div>
</div>

{soil_section}

<h2 id="insights">05. Agricultural decision support</h2>
    <div class="panel">{insights}</div>
    {soil_insights}

<div class="panel">
<p>Compare vegetation observations with rainfall,
temperature, dry spells and crop classification
before investigating potential crop stress.</p>

<p>Use prolonged dry spells to prioritise
field scouting and soil moisture assessment.</p>

<p>Interpret NDVI cautiously when observation
coverage, crop type or growth stage differs.</p>

<p>Obtain verified soil properties before making
soil amendment or drainage recommendations.</p>
</div>

<h2 id="data">06. Integrated field-season data</h2>

<div class="panel table-container">{table}</div>

<h2 id="sources">07. Data sources and limitations</h2>

<div class="panel">
<p>Field boundaries: canonical grower GeoJSON.</p>
<p>Weather: NASA POWER daily observations.</p>
<p>Vegetation: Sentinel-2 NDVI seasonal metrics.</p>
<p>Crop classification: Assignment 3 CDL analysis.</p>
<p>Soil: ISRIC SoilGrids modelled soil properties
at 250 m native resolution, where available.
USDA SSURGO attributes are retained separately
when available.</p>
<p>SoilGrids properties are static field characteristics,
not annually measured soil conditions.</p>

<p>Observed NDVI is not a direct yield measurement.
Associations are descriptive and do not establish
causation. Missing seasonal metrics and soil
attributes must not be interpreted as zero.</p>
</div>

</main>

<footer>
Row Crop Intelligence |
My Farm Advisor |
Final Project
</footer>

</body>
</html>
"""

    output.parent.mkdir(
        parents=True, exist_ok=True
    )

    output.write_text(
        document, encoding="utf-8"
    )

    print("Dashboard generated successfully.")
    print("Grower:", grower)
    print("Fields:", fields)
    print("Seasons:", valid["year"].nunique())
    print("Charts:", len(figures))
    print("Output:", output)
    print("Size (MB):", round(
        output.stat().st_size / 1024**2, 2
    ))


if __name__ == "__main__":

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--data-dir", required=True, type=Path
    )

    parser.add_argument(
        "--output", required=True, type=Path
    )

    args = parser.parse_args()

    generate_dashboard(
        args.data_dir,
        args.output
    )
