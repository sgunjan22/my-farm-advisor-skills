"""
Associate observed vegetation changes with weather conditions.

Associations describe temporal overlap, not causation.
"""

import pandas as pd


def generate_associations(weather, events):

    records = []

    vegetation_events = events.loc[
        events["event_type"].isin([
            "ndvi_increase",
            "ndvi_decline",
        ])
    ]

    for event in vegetation_events.itertuples():

        interval = weather.loc[
            (weather["date"] > event.start)
            & (weather["date"] <= event.end)
        ]

        if interval.empty:
            continue

        rainfall = float(interval["precip_mm"].sum())

        gdd = float(interval["daily_gdd"].sum())

        heat_days = int(
            (interval["temp_max_c"] >= 35).sum()
        )

        dry_days = int(
            (interval["precip_mm"] < 1).sum()
        )

        direction = (
            "increased"
            if event.value > 0
            else "declined"
        )

        caption = (
            f"NDVI {direction} by {abs(event.value):.3f}; "
            f"{rainfall:.1f} mm rain, "
            f"{gdd:.0f} GDD, "
            f"{heat_days} heat days and "
            f"{dry_days} dry days during the interval."
        )

        records.append({
            "event_type": event.event_type,
            "start": event.start,
            "end": event.end,
            "ndvi_change": event.value,
            "rainfall_mm": rainfall,
            "interval_gdd": gdd,
            "heat_days": heat_days,
            "dry_days": dry_days,
            "caption": caption,
        })

    return pd.DataFrame(
        records,
        columns=[
            "event_type",
            "start",
            "end",
            "ndvi_change",
            "rainfall_mm",
            "interval_gdd",
            "heat_days",
            "dry_days",
            "caption",
        ],
    )
