
"""SoilGrids visualizations and agricultural insights."""

import html

import pandas as pd
import plotly.express as px


DEPTH_ORDER = ["0-5cm", "5-15cm", "15-30cm"]

COLORS = {
    "Sand": "#D8B477",
    "Silt": "#83A99A",
    "Clay": "#A87959",
}


def create_soil_figures(profile):

    texture = profile[
        profile["property"].isin(["sand", "silt", "clay"])
    ].copy()

    texture["property"] = texture["property"].str.title()

    fig_texture = px.bar(
        texture,
        x="depth",
        y="mean",
        color="property",
        facet_col="field_id",
        facet_col_wrap=2,
        category_orders={
            "depth": DEPTH_ORDER,
            "property": ["Sand", "Silt", "Clay"],
        },
        color_discrete_map=COLORS,
        title="Soil texture composition by depth",
        labels={
            "mean": "Composition (%)",
            "depth": "Soil depth",
            "property": "Soil texture",
        },
    )

    fig_texture.update_layout(barmode="stack")

    figures = [fig_texture]

    specifications = [
        (
            "soil_organic_carbon",
            "Soil organic carbon by depth",
            "Organic carbon (g/kg)",
        ),
        (
            "soil_ph",
            "Soil pH by depth",
            "Soil pH",
        ),
        (
            "bulk_density",
            "Soil bulk density by depth",
            "Bulk density (g/cm³)",
        ),
    ]

    for prop, title, unit in specifications:

        data = profile[
            profile["property"] == prop
        ].copy()

        fig = px.bar(
            data,
            x="depth",
            y="mean",
            color="field_id",
            barmode="group",
            category_orders={"depth": DEPTH_ORDER},
            title=title,
            labels={
                "mean": unit,
                "depth": "Soil depth",
                "field_id": "Field",
            },
            hover_data=[
                "minimum",
                "maximum",
                "field_coverage_pct",
            ],
            color_discrete_sequence=[
                "#527F69",
                "#D2A36B",
                "#668FB3",
            ],
        )

        fig.update_traces(
            texttemplate="%{y:.2f}",
            textposition="outside",
            cliponaxis=False,
        )

        fig.update_yaxes(rangemode="tozero")

        figures.append(fig)

    return figures


def create_soil_cards(soil, kpi):

    cards = []

    metrics = [
        (
            "Soil pH",
            "soilgrids_soil_ph_0_30cm",
            "",
        ),
        (
            "Organic carbon",
            "soilgrids_soil_organic_carbon_0_30cm",
            " g/kg",
        ),
        (
            "Bulk density",
            "soilgrids_bulk_density_0_30cm",
            " g/cm³",
        ),
        (
            "Minimum soil coverage",
            "soil_minimum_coverage_pct",
            "%",
        ),
    ]

    for label, column, unit in metrics:

        values = soil[column].dropna()

        if values.empty:
            value = "Unavailable"
        elif column == "soil_minimum_coverage_pct":
            value = f"{values.min():.1f}{unit}"
        else:
            value = f"{values.mean():.2f}{unit}"

        note = (
            "Minimum across available fields"
            if column == "soil_minimum_coverage_pct"
            else "0–30 cm | Mean of available fields"
        )

        cards.append(kpi(label, value, note))

    return "".join(cards)


def create_soil_table(soil):

    columns = {
        "field_id": "Field ID",
        "soilgrids_soil_ph_0_30cm": "pH",
        "soilgrids_soil_organic_carbon_0_30cm": "SOC (g/kg)",
        "soilgrids_bulk_density_0_30cm": "Bulk density (g/cm³)",
        "soilgrids_sand_0_30cm": "Sand (%)",
        "soilgrids_silt_0_30cm": "Silt (%)",
        "soilgrids_clay_0_30cm": "Clay (%)",
        "soil_minimum_coverage_pct": "Coverage (%)",
    }

    return (
        soil[list(columns)]
        .rename(columns=columns)
        .round(2)
        .to_html(
            index=False,
            classes="data-table",
            border=0,
            na_rep="Unavailable",
        )
    )


def create_soil_insights(soil, profile):

    sections = []

    for _, row in soil.iterrows():

        field_id = html.escape(str(row["field_id"]))

        ph = row["soilgrids_soil_ph_0_30cm"]
        soc = row["soilgrids_soil_organic_carbon_0_30cm"]
        density = row["soilgrids_bulk_density_0_30cm"]
        clay = row["soilgrids_clay_0_30cm"]
        silt = row["soilgrids_silt_0_30cm"]

        findings = []

        if pd.notna(ph):
            findings.append(
                f"<p><strong>Soil acidity:</strong> "
                f"Estimated pH is {ph:.2f}. "
                "Confirm soil pH through laboratory testing "
                "before deciding on lime or amendments.</p>"
            )

        if pd.notna(clay) and pd.notna(silt):
            findings.append(
                f"<p><strong>Soil texture:</strong> "
                f"Clay content is {clay:.1f}% and "
                f"silt content is {silt:.1f}%. "
                "Consider texture when investigating drainage, "
                "water retention and rainfall exposure.</p>"
            )

        if pd.notna(soc):
            findings.append(
                f"<p><strong>Organic carbon:</strong> "
                f"Estimated concentration is {soc:.2f} g/kg. "
                "Consider residue retention and cover crops "
                "as potential soil conservation practices.</p>"
            )

        if pd.notna(density):
            findings.append(
                f"<p><strong>Bulk density:</strong> "
                f"Estimated mean is {density:.2f} g/cm³. "
                "Assess possible root restriction using "
                "soil texture and field measurements.</p>"
            )

        field_profile = profile[
            profile["field_id"] == row["field_id"]
        ]

        carbon = field_profile[
            field_profile["property"] == "soil_organic_carbon"
        ].set_index("depth")["mean"]

        if (
            "0-5cm" in carbon.index
            and "15-30cm" in carbon.index
            and carbon["0-5cm"] > 0
        ):

            difference = 100 * (
                carbon["15-30cm"] / carbon["0-5cm"] - 1
            )

            findings.append(
                f"<p><strong>Carbon depth profile:</strong> "
                f"Organic carbon at 15–30 cm is "
                f"{abs(difference):.1f}% "
                f"{'lower' if difference < 0 else 'higher'} "
                "than at 0–5 cm. "
                "This is a spatial depth comparison, "
                "not a historical trend.</p>"
            )

        sections.append(
            f"<h3>Field: {field_id}</h3>"
            + "".join(findings)
        )

    return "".join(sections)

