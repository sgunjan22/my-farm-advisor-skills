"""Generate evidence-based agricultural insights."""

import html
import pandas as pd


def insight_card(title, value, finding, action):

    return f"""
    <div class="insight-card">
        <h3>{html.escape(title)}</h3>
        <div class="insight-value">
            {html.escape(str(value))}
        </div>
        <p>{html.escape(finding)}</p>
        <p><strong>Recommended action:</strong>
        {html.escape(action)}</p>
    </div>
    """


def generate_insights(summary):

    cards = []

    for field_id, df in summary.groupby("field_id"):

        df = df.dropna(subset=["year"]).sort_values("year")

        if df.empty:
            continue

        field_cards = []

        # 1. Vegetation performance
        ndvi = df.dropna(subset=["mean_observed_ndvi"])

        if len(ndvi) >= 2:

            first = ndvi.iloc[0]
            last = ndvi.iloc[-1]

            start = first["mean_observed_ndvi"]
            end = last["mean_observed_ndvi"]

            if start > 0:

                change = 100 * (end - start) / start

                field_cards.append(insight_card(
                    "Vegetation performance",
                    f"{change:+.1f}%",
                    f"Mean observed NDVI changed from "
                    f"{start:.3f} in {int(first['year'])} "
                    f"to {end:.3f} in {int(last['year'])}.",
                    "Investigate crop development, "
                    "management practices and satellite "
                    "observation timing before attributing "
                    "the change to crop stress."
                ))

        # 2. Lowest rainfall season
        rain = df.dropna(subset=["total_precip_mm"])

        if not rain.empty:

            driest = rain.loc[
                rain["total_precip_mm"].idxmin()
            ]

            field_cards.append(insight_card(
                "Lowest seasonal rainfall",
                f"{driest['total_precip_mm']:.1f} mm",
                f"The lowest observed seasonal rainfall "
                f"occurred in {int(driest['year'])}.",
                "Investigate moisture availability "
                "during critical crop development stages."
            ))

        # 3. Longest dry spell
        dry = df.dropna(subset=["longest_dry_spell_days"])

        if not dry.empty:

            worst = dry.loc[
                dry["longest_dry_spell_days"].idxmax()
            ]

            field_cards.append(insight_card(
                "Longest dry spell",
                f"{worst['longest_dry_spell_days']:.0f} days",
                f"Recorded in {int(worst['year'])}, "
                f"with seasonal rainfall of "
                f"{worst['total_precip_mm']:.1f} mm.",
                "Monitor rainfall distribution and "
                "soil moisture rather than relying "
                "only on seasonal rainfall totals."
            ))

        # 4. Satellite observation quality
        latest = df.iloc[-1]

        if pd.notna(latest["ndvi_usable_pct"]):

            field_cards.append(insight_card(
                "Satellite observation quality",
                f"{latest['ndvi_usable_pct']:.1f}%",
                f"In {int(latest['year'])}, "
                f"{latest['usable_ndvi']:.0f} of "
                f"{latest['ndvi_observations']:.0f} "
                f"observations were usable. "
                f"Maximum observation gap: "
                f"{latest['max_ndvi_gap_days']:.0f} days.",
                "Consider observation frequency and "
                "growth-stage coverage when comparing "
                "NDVI between seasons."
            ))

        # 5. Crop composition
        crops = df.dropna(subset=["dominant_crop"])

        if not crops.empty:

            first = crops.iloc[0]
            last = crops.iloc[-1]

            field_cards.append(insight_card(
                "Dominant crop composition",
                f"{last['dominant_crop']}",
                f"The dominant crop was "
                f"{first['dominant_crop']} in "
                f"{int(first['year'])} and "
                f"{last['dominant_crop']} in "
                f"{int(last['year'])}. Latest dominant "
                f"crop share: "
                f"{last['dominant_crop_pct']:.1f}%.",
                "Account for crop type and mixed "
                "classification when interpreting NDVI."
            ))

        # 6. Sustainability exposure
        exposure = df.dropna(
            subset=["heavy_rain_exposure_pct"]
        )

        if not exposure.empty:

            highest = exposure.loc[
                exposure["heavy_rain_exposure_pct"].idxmax()
            ]

            field_cards.append(insight_card(
                "Heavy-rain exposure",
                f"{highest['heavy_rain_exposure_pct']:.2f}%",
                f"The highest heavy-rain exposure "
                f"occurred in {int(highest['year'])}, "
                f"with {highest['heavy_rain_days']:.0f} "
                f"heavy-rain days.",
                "Inspect drainage and ground cover "
                "where appropriate. This indicator "
                "does not measure actual erosion."
            ))

        cards.append(
            f"<h3>Field: {html.escape(str(field_id))}</h3>"
            + '<div class="insight-grid">'
            + "".join(field_cards)
            + "</div>"
        )

    return "".join(cards)
