"""
Automated event detection for field-season storylines.

Assignment 3
"""

import pandas as pd

from storyline_metrics import find_dry_spells


def make_event(
    event_type,
    start,
    end,
    value,
    unit,
    caption,
    panel,
):
    """Create a standard event record."""

    return {
        "event_type": event_type,
        "start": pd.Timestamp(start),
        "end": pd.Timestamp(end),
        "value": float(value),
        "unit": unit,
        "caption": caption,
        "panel": panel,
    }


def consecutive_episodes(weather, condition):
    """Group consecutive qualifying weather days."""

    selected = weather.loc[condition].copy()

    if selected.empty:
        return []

    selected = selected.sort_values("date")

    selected["group"] = (
        selected["date"].diff().dt.days.ne(1)
    ).cumsum()

    return [
        group.copy()
        for _, group in selected.groupby("group")
    ]


def detect_weather_events(
    weather,
    heavy_rain_mm=25.0,
    dry_threshold_mm=1.0,
    dry_min_days=7,
    heat_temp_c=35.0,
    cold_temp_c=5.0,
):
    """Detect significant weather events."""

    events = []

    # Heavy rainfall events
    heavy = weather.loc[
        weather["precip_mm"] >= heavy_rain_mm
    ]

    for row in heavy.itertuples():

        events.append(make_event(
            "heavy_rain",
            row.date,
            row.date,
            row.precip_mm,
            "mm",
            f"Heavy precipitation: {row.precip_mm:.1f} mm.",
            "precipitation",
        ))

    # Dry spells
    dry_spells = find_dry_spells(
        weather,
        threshold=dry_threshold_mm,
        min_days=dry_min_days,
    )

    for spell in dry_spells:

        events.append(make_event(
            "dry_spell",
            spell["start"],
            spell["end"],
            spell["days"],
            "days",
            (
                f"{spell['days']}-day dry spell "
                f"(<{dry_threshold_mm:g} mm/day)."
            ),
            "precipitation",
        ))

    # Heat episodes
    heat_groups = consecutive_episodes(
        weather,
        weather["temp_max_c"] >= heat_temp_c,
    )

    for group in heat_groups:

        peak = group["temp_max_c"].max()
        days = len(group)

        events.append(make_event(
            "heat_episode",
            group["date"].min(),
            group["date"].max(),
            peak,
            "degC",
            (
                f"{days}-day heat episode; "
                f"maximum {peak:.1f} C."
            ),
            "temperature",
        ))

    # Cold episodes
    cold_groups = consecutive_episodes(
        weather,
        weather["temp_min_c"] <= cold_temp_c,
    )

    for group in cold_groups:

        minimum = group["temp_min_c"].min()

        events.append(make_event(
            "cold_episode",
            group["date"].min(),
            group["date"].max(),
            minimum,
            "degC",
            (
                f"{len(group)}-day cold episode; "
                f"minimum {minimum:.1f} C."
            ),
            "temperature",
        ))

    # Frost episodes
    frost_groups = consecutive_episodes(
        weather,
        weather["temp_min_c"] <= 0,
    )

    for group in frost_groups:

        minimum = group["temp_min_c"].min()

        events.append(make_event(
            "frost_episode",
            group["date"].min(),
            group["date"].max(),
            minimum,
            "degC",
            (
                f"{len(group)}-day potential frost episode; "
                f"minimum {minimum:.1f} C."
            ),
            "temperature",
        ))

    return events


def detect_ndvi_events(
    ndvi,
    min_valid_pct=70.0,
    change_threshold=0.15,
    max_gap_days=30,
):
    """Detect vegetation changes and data quality events."""

    events = []

    df = ndvi.copy()

    df["date"] = pd.to_datetime(df["date"])

    df = df.sort_values("date")

    usable_mask = (
        df["valid_pct"].ge(min_valid_pct)
        & df["ndvi_mean"].between(-1, 1)
    )

    # Rejected observations
    rejected = df.loc[~usable_mask]

    for row in rejected.itertuples():

        events.append(make_event(
            "invalid_ndvi",
            row.date,
            row.date,
            row.valid_pct,
            "percent",
            (
                "NDVI observation rejected: "
                f"{row.valid_pct:.1f}% valid pixels."
            ),
            "ndvi",
        ))

    usable = df.loc[usable_mask].copy()

    if usable.empty:
        return events

    # Highest observed NDVI
    peak = usable.loc[
        usable["ndvi_mean"].idxmax()
    ]

    events.append(make_event(
        "ndvi_peak",
        peak["date"],
        peak["date"],
        peak["ndvi_mean"],
        "NDVI",
        (
            "Highest observed mean NDVI: "
            f"{peak['ndvi_mean']:.3f}."
        ),
        "ndvi",
    ))

    # Compare consecutive usable observations
    rows = list(usable.itertuples())

    for previous, current in zip(rows, rows[1:]):

        change = (
            current.ndvi_mean
            - previous.ndvi_mean
        )

        gap = (
            current.date - previous.date
        ).days

        if gap > max_gap_days:

            events.append(make_event(
                "ndvi_gap",
                previous.date,
                current.date,
                gap,
                "days",
                f"{gap}-day gap between usable NDVI observations.",
                "ndvi",
            ))

        if abs(change) >= change_threshold:

            event_type = (
                "ndvi_increase"
                if change > 0
                else "ndvi_decline"
            )

            direction = (
                "increased"
                if change > 0
                else "declined"
            )

            caption = (
                f"Mean NDVI {direction} by "
                f"{abs(change):.3f} over {gap} days."
            )

            if gap > max_gap_days:
                caption += " Sparse observations."

            events.append(make_event(
                event_type,
                previous.date,
                current.date,
                change,
                "NDVI",
                caption,
                "ndvi",
            ))

    return events


def detect_all_events(weather, ndvi):
    """Generate weather and vegetation events."""

    ndvi = ndvi.copy()
    ndvi["date"] = pd.to_datetime(ndvi["date"])

    ndvi = ndvi.loc[
        ndvi["date"].between(
            weather["date"].min(),
            weather["date"].max(),
        )
    ]

    events = (
        detect_weather_events(weather)
        + detect_ndvi_events(ndvi)
    )

    return pd.DataFrame(
        events,
        columns=[
            "event_type",
            "start",
            "end",
            "value",
            "unit",
            "caption",
            "panel",
        ],
    ).sort_values(
        ["start", "event_type"]
    ).reset_index(drop=True)


def select_key_events(events):
    """Select representative events for dashboard annotations."""

    selected = []

    rules = {
        "heavy_rain": "max",
        "dry_spell": "max",
        "heat_episode": "max",
        "frost_episode": "min",
        "ndvi_peak": "max",
        "ndvi_increase": "max",
        "ndvi_decline": "min",
        "invalid_ndvi": "min",
    }

    for event_type, direction in rules.items():

        group = events.loc[
            events["event_type"] == event_type
        ]

        if group.empty:
            continue

        index = (
            group["value"].idxmax()
            if direction == "max"
            else group["value"].idxmin()
        )

        selected.append(index)

    return events.loc[selected].sort_values(
        "start"
    ).reset_index(drop=True)
