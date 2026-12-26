"""
Field-Season Weather & NDVI Storyline Dashboard.
Assignment 3

Generate one dashboard per field-year.
"""

import argparse
import os
import textwrap

from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import pandas as pd

from storyline_data import load_field_season
from storyline_associations import generate_associations
from storyline_metrics import calculate_summary
from storyline_events import (
    detect_all_events,
    select_key_events,
)


COLORS = {
    "ndvi": "#238653",
    "rain": "#397DB5",
    "heat": "#D66B35",
    "cold": "#648EB8",
    "mean": "#56616D",
    "dry": "#D4A04E",
    "gdd": "#8064A2",
    "invalid": "#BD4848",
}


def generate_dashboard(data, output):

    weather = data["weather"]
    ndvi = data["ndvi"]

    summary = calculate_summary(weather)

    events = detect_all_events(weather, ndvi)
    associations = generate_associations(weather, events)

    for association in associations.itertuples():

        match = (
            events["event_type"].eq(association.event_type)
            & events["start"].eq(association.start)
            & events["end"].eq(association.end)
        )

        events.loc[match, "caption"] = association.caption

    key_events = select_key_events(events)

    plt.rcParams.update({
        "font.family": "DejaVu Sans",
        "font.size": 10,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.labelcolor": "#334155",
        "axes.edgecolor": "#CBD5E1",
        "xtick.color": "#475569",
        "ytick.color": "#475569",
    })

    fig, axes = plt.subplots(
        4, 1,
        figsize=(15, 13),
        sharex=True,
        gridspec_kw={
            "height_ratios": [1.2, 1, 1.2, 1]
        },
    )

    fig.patch.set_facecolor("#FFFFFF")

    fig.subplots_adjust(
        top=0.80,
        bottom=0.21,
        left=0.09,
        right=0.96,
        hspace=0.35,
    )

    ax_ndvi, ax_rain, ax_temp, ax_gdd = axes

    # Header
    fig.text(
        0.09, 0.96,
        "FIELD-SEASON WEATHER & NDVI STORYLINE",
        fontsize=23,
        fontweight="bold",
        color="#173B32",
    )

    fig.text(
        0.09, 0.925,
        f"Field {data['field_id']} | "
        f"{data['year']} | "
        f"Dominant CDL crop: {data['crop']} "
        f"({data['crop_pct']:.2f}%)",
        fontsize=13,
        color="#334155",
    )

    crop_note = (
        "Mixed-crop field; NDVI represents the full polygon."
        if data["mixed_crop"]
        else "NDVI represents the full field polygon."
    )

    fig.text(
        0.09, 0.902,
        crop_note,
        fontsize=10,
        color="#64748B",
    )

    usable = ndvi.loc[ndvi["usable"]]

    peak_ndvi = (
        f"{usable['ndvi_mean'].max():.3f}"
        if not usable.empty
        else "N/A"
    )

    kpis = [
        (
            "SEASONAL PRECIPITATION",
            f"{summary['total_precip_mm']:.1f} mm"
        ),
        (
            "CUMULATIVE GDD",
            f"{summary['total_gdd']:,.1f} °C·days"
        ),
        (
            "OBSERVED PEAK NDVI",
            peak_ndvi
        ),
        (
            "LONGEST DRY SPELL",
            f"{summary['longest_dry_spell_days']} days"
        ),
    ]

    for i, (label, value) in enumerate(kpis):

        x = 0.09 + i * 0.225

        fig.text(
            x, 0.873,
            label,
            fontsize=9,
            color="#64748B",
        )

        fig.text(
            x, 0.845,
            value,
            fontsize=20,
            fontweight="bold",
            color="#173B32",
        )

    # Panel 1: NDVI
    ax_ndvi.set_title(
        "01  Vegetation development",
        loc="left",
        fontweight="bold",
    )

    ax_ndvi.plot(
        ndvi["date"],
        ndvi["plot_ndvi"],
        color=COLORS["ndvi"],
        linestyle="--",
        linewidth=1.5,
        alpha=0.65,
        label="Observation guide",
    )

    ax_ndvi.scatter(
        usable["date"],
        usable["ndvi_mean"],
        color=COLORS["ndvi"],
        s=42,
        zorder=5,
        label="Usable Sentinel-2 NDVI",
    )

    rejected = ndvi.loc[~ndvi["usable"]]

    for i, row in enumerate(rejected.itertuples()):

        ax_ndvi.axvline(
            row.date,
            color=COLORS["invalid"],
            linestyle=":",
            alpha=0.8,
            label=(
                "Rejected observation"
                if i == 0 else None
            ),
        )

    # Highlight long gaps between usable observations.
    gap_events = events.loc[
        events["event_type"] == "ndvi_gap"
    ]

    for i, gap in enumerate(gap_events.itertuples()):
        ax_ndvi.axvspan(
            gap.start,
            gap.end,
            color="#94A3B8",
            alpha=0.10,
            label="Sparse coverage (>30 days)" if i == 0 else None,
        )

    ax_ndvi.set_ylabel("Mean NDVI")
    ax_ndvi.set_ylim(-1.05, 1.05)

    # Panel 2: precipitation
    ax_rain.set_title(
        "02  Daily precipitation",
        loc="left",
        fontweight="bold",
    )

    ax_rain.bar(
        weather["date"],
        weather["precip_mm"],
        width=0.85,
        color=COLORS["rain"],
        label="Daily precipitation",
    )

    ax_rain.axhline(
        25,
        color=COLORS["rain"],
        linestyle=":",
        linewidth=1,
        label="Heavy rainfall threshold",
    )

    dry_events = events.loc[
        events["event_type"] == "dry_spell"
    ]

    for i, row in enumerate(dry_events.itertuples()):

        ax_rain.axvspan(
            row.start - pd.Timedelta(hours=12),
            row.end + pd.Timedelta(hours=12),
            color=COLORS["dry"],
            alpha=0.17,
            label="Dry spell" if i == 0 else None,
        )

    ax_rain.set_ylabel("Precipitation (mm)")

    # Panel 3: temperature
    ax_temp.set_title(
        "03  Temperature and extremes",
        loc="left",
        fontweight="bold",
    )

    ax_temp.fill_between(
        weather["date"],
        weather["temp_min_c"],
        weather["temp_max_c"],
        color="#DCE6ED",
        alpha=0.55,
    )

    for col, color, label in [
        ("temp_max_c", COLORS["heat"], "Maximum"),
        ("temp_mean_c", COLORS["mean"], "Mean"),
        ("temp_min_c", COLORS["cold"], "Minimum"),
    ]:

        ax_temp.plot(
            weather["date"],
            weather[col],
            color=color,
            linewidth=1.0,
            label=label,
        )

    ax_temp.axhline(
        35,
        color=COLORS["heat"],
        linestyle=":",
        linewidth=1,
    )

    ax_temp.axhline(
        0,
        color=COLORS["cold"],
        linestyle=":",
        linewidth=1,
    )

    heat_events = events.loc[
        events["event_type"] == "heat_episode"
    ]

    for row in heat_events.itertuples():

        ax_temp.axvspan(
            row.start - pd.Timedelta(hours=12),
            row.end + pd.Timedelta(hours=12),
            color=COLORS["heat"],
            alpha=0.12,
        )

    ax_temp.set_ylabel("Temperature (°C)")

    # Panel 4: cumulative GDD
    ax_gdd.set_title(
        "04  Cumulative growing degree days",
        loc="left",
        fontweight="bold",
    )

    ax_gdd.plot(
        weather["date"],
        weather["cumulative_gdd"],
        color=COLORS["gdd"],
        linewidth=2.2,
        label=f"Base {data['base_temp']:g}°C",
    )

    ax_gdd.fill_between(
        weather["date"],
        0,
        weather["cumulative_gdd"],
        color=COLORS["gdd"],
        alpha=0.10,
    )

    ax_gdd.set_ylabel("GDD (°C·days)")
    ax_gdd.set_xlabel("Season date")

    # Automatically annotate selected events.
    for event in key_events.itertuples():

        if event.event_type == "ndvi_peak":

            ax_ndvi.annotate(
                f"Observed peak {event.value:.3f}",
                xy=(event.start, event.value),
                xytext=(0, 18),
                textcoords="offset points",
                ha="center",
                fontsize=9,
                color=COLORS["ndvi"],
                arrowprops={"arrowstyle": "-"},
            )

        elif event.event_type == "heavy_rain":

            ax_rain.annotate(
                f"{event.value:.1f} mm",
                xy=(event.start, event.value),
                xytext=(12, 12),
                textcoords="offset points",
                fontsize=9,
                arrowprops={"arrowstyle": "-"},
            )

        elif event.event_type == "dry_spell":

            midpoint = event.start + (
                event.end - event.start
            ) / 2

            ax_rain.text(
                midpoint,
                0.80,
                f"{event.value:.0f}-day dry spell",
                transform=ax_rain.get_xaxis_transform(),
                ha="center",
                fontsize=9,
                color="#96621C",
            )

        elif event.event_type in [
            "heat_episode",
            "frost_episode",
        ]:

            is_heat = event.event_type == "heat_episode"

            col = (
                "temp_max_c"
                if is_heat else "temp_min_c"
            )

            episode = weather.loc[
                weather["date"].between(
                    event.start, event.end
                )
            ]

            idx = (
                episode[col].idxmax()
                if is_heat
                else episode[col].idxmin()
            )

            date = weather.loc[idx, "date"]

            ax_temp.annotate(
                f"{event.value:.1f}°C",
                xy=(date, event.value),
                xytext=(
                    -12,
                    13 if is_heat else -15
                ),
                textcoords="offset points",
                ha="right",
                fontsize=9,
                arrowprops={"arrowstyle": "-"},
            )

    # Shared date axis
    for ax in axes:

        ax.set_xlim(
            weather["date"].min(),
            weather["date"].max(),
        )

        ax.grid(
            axis="y",
            alpha=0.18,
            linewidth=0.6,
        )

        ax.legend(
            loc="upper left",
            fontsize=8,
            frameon=False,
            ncol=3,
        )

    ax_gdd.xaxis.set_major_locator(
        mdates.MonthLocator()
    )

    ax_gdd.xaxis.set_major_formatter(
        mdates.DateFormatter("%b")
    )

    # Concise automatically generated captions.
    fig.text(
        0.09, 0.155,
        "KEY SEASON OBSERVATIONS",
        fontsize=11,
        fontweight="bold",
        color="#173B32",
    )

    captions = []

    for event in key_events.itertuples():

        date_label = event.start.strftime("%d %b")

        if event.start != event.end:

            date_label += (
                " - " + event.end.strftime("%d %b")
            )

        captions.append(
            f"{date_label}: {event.caption}"
        )

    for i, caption in enumerate(captions):

        column = i // 4
        row = i % 4

        fig.text(
            0.09 + column * 0.45,
            0.138 - row * 0.026,
            textwrap.fill(caption, width=90),
            fontsize=8,
            color="#334155",
            va="top",
        )

    # Data quality and provenance.
    gap = data["max_ndvi_gap"]

    quality = (
        f"NDVI: {data['usable_count']} usable, "
        f"{data['rejected_count']} rejected; "
        f"maximum usable observation gap: "
        f"{gap if gap is not None else 'N/A'} days."
    )

    fig.text(
        0.09, 0.035,
        quality,
        fontsize=8,
        color="#64748B",
    )

    fig.text(
        0.09, 0.022,
        "Sources: NASA POWER daily weather | "
        "USDA CDL | Sentinel-2. "
        "Weather associations do not establish causation.",
        fontsize=8,
        color="#64748B",
    )

    fig.text(
        0.09, 0.009,
        f"Analysis window: {weather['date'].min():%d %b} - "
        f"{weather['date'].max():%d %b}; "
        "simplified uncapped GDD. "
        "Dashed NDVI lines are visual guides only.",
        fontsize=8,
        color="#64748B",
    )

    output = Path(output)

    output.parent.mkdir(
        parents=True, exist_ok=True
    )

    fig.savefig(
        output,
        dpi=200,
        facecolor="white",
        bbox_inches=None
    )

    plt.close(fig)

    # Machine-readable events
    events.to_csv(
        output.with_suffix(".events.csv"),
        index=False,
    )

    events.to_json(
        output.with_suffix(".events.json"),
        orient="records",
        date_format="iso",
        indent=2,
    )

    return output


def main():

    parser = argparse.ArgumentParser(
        description="Generate field-season storylines"
    )

    parser.add_argument("--farm", required=True)
    parser.add_argument("--field-id", required=True)
    parser.add_argument("--year", required=True, type=int)
    parser.add_argument("--output-dir", required=True)
    parser.add_argument("--base-temp", type=float, default=10)
    parser.add_argument("--season-start", default="03-01")
    parser.add_argument("--season-end", default="11-30")

    args = parser.parse_args()

    data = load_field_season(
        farm=args.farm,
        field_id=args.field_id,
        year=args.year,
        base_temp=args.base_temp,
        start_month_day=args.season_start,
        end_month_day=args.season_end,
    )

    output = (
        Path(args.output_dir)
        / f"{data['field_slug']}_{args.year}_storyline.png"
    )

    result = generate_dashboard(data, output)

    print("Dashboard generated successfully:")
    print(result)


if __name__ == "__main__":
    main()
