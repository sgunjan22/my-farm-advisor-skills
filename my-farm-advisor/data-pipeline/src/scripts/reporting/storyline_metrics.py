"""
Weather metrics for the Field-Season Weather & NDVI Storyline.
Assignment 3
"""

import numpy as np
import pandas as pd


REQUIRED_COLUMNS = [
    "field_id",
    "date",
    "T2M",
    "T2M_MAX",
    "T2M_MIN",
    "PRECTOTCORR",
]


def prepare_weather(
    weather,
    field_id,
    year,
    start_month_day="03-01",
    end_month_day="11-30",
    base_temp=10.0,
):
    """Validate and prepare daily weather for one field-season."""

    missing_columns = set(REQUIRED_COLUMNS) - set(weather.columns)

    if missing_columns:
        raise ValueError(
            f"Missing required columns: {missing_columns}"
        )

    df = weather.loc[
        weather["field_id"].astype(str) == str(field_id)
    ].copy()

    df["date"] = pd.to_datetime(
        df["date"], errors="coerce"
    )

    if df["date"].isna().any():
        raise ValueError("Invalid weather dates found")

    start = pd.Timestamp(f"{year}-{start_month_day}")
    end = pd.Timestamp(f"{year}-{end_month_day}")

    df = df.loc[
        df["date"].between(start, end)
    ].sort_values("date")

    if df.empty:
        raise ValueError("No weather data for selected season")

    if df["date"].duplicated().any():
        raise ValueError("Duplicate weather dates found")

    expected = pd.date_range(start, end, freq="D")

    missing_dates = expected.difference(df["date"])

    if len(missing_dates):
        raise ValueError(
            f"Missing {len(missing_dates)} daily weather records"
        )

    numeric_columns = [
        "T2M",
        "T2M_MAX",
        "T2M_MIN",
        "PRECTOTCORR",
    ]

    for col in numeric_columns:
        df[col] = pd.to_numeric(
            df[col], errors="coerce"
        )
        df[col] = df[col].replace(-999, np.nan)

    if not np.isfinite(df[numeric_columns]).all().all():
        raise ValueError("Missing or invalid weather values")

    if (df["PRECTOTCORR"] < 0).any():
        raise ValueError("Negative precipitation found")

    if (df["T2M_MIN"] > df["T2M_MAX"]).any():
        raise ValueError("Invalid temperature range")

    if (
        (df["T2M"] < df["T2M_MIN"] - 0.1)
        | (df["T2M"] > df["T2M_MAX"] + 0.1)
    ).any():
        raise ValueError("Mean temperature outside daily range")

    df = df.rename(
        columns={
            "T2M": "temp_mean_c",
            "T2M_MAX": "temp_max_c",
            "T2M_MIN": "temp_min_c",
            "PRECTOTCORR": "precip_mm",
        }
    )

    df["daily_gdd"] = (
        (df["temp_max_c"] + df["temp_min_c"]) / 2
        - base_temp
    ).clip(lower=0)

    df["cumulative_gdd"] = df["daily_gdd"].cumsum()

    df["cumulative_precip_mm"] = (
        df["precip_mm"].cumsum()
    )

    df["rolling_7d_precip_mm"] = (
        df["precip_mm"]
        .rolling(window=7, min_periods=7)
        .sum()
    )

    return df.reset_index(drop=True)


def find_dry_spells(weather, threshold=1.0, min_days=7):
    """Identify consecutive dry days."""

    spells = []
    start = None
    count = 0

    for row in weather.itertuples():

        if row.precip_mm < threshold:

            if start is None:
                start = row.date

            count += 1

        else:

            if count >= min_days:
                spells.append({
                    "start": start,
                    "end": previous_date,
                    "days": count,
                })

            start = None
            count = 0

        previous_date = row.date

    if count >= min_days:
        spells.append({
            "start": start,
            "end": previous_date,
            "days": count,
        })

    return spells


def calculate_summary(
    weather,
    heavy_rain_mm=25.0,
    heat_temp_c=35.0,
    cold_temp_c=5.0,
):
    """Calculate seasonal weather indicators."""

    dry_spells = find_dry_spells(weather)

    return {
        "season_start": weather["date"].min(),
        "season_end": weather["date"].max(),
        "season_days": len(weather),

        "total_precip_mm": float(
            weather["precip_mm"].sum()
        ),

        "mean_temp_c": float(
            weather["temp_mean_c"].mean()
        ),

        "max_temp_c": float(
            weather["temp_max_c"].max()
        ),

        "min_temp_c": float(
            weather["temp_min_c"].min()
        ),

        "max_daily_precip_mm": float(
            weather["precip_mm"].max()
        ),

        "heavy_rain_days": int(
            (weather["precip_mm"] >= heavy_rain_mm).sum()
        ),

        "heat_days": int(
            (weather["temp_max_c"] >= heat_temp_c).sum()
        ),

        "cold_days": int(
            (weather["temp_min_c"] <= cold_temp_c).sum()
        ),

        "frost_days": int(
            (weather["temp_min_c"] <= 0).sum()
        ),

        "total_gdd": float(
            weather["daily_gdd"].sum()
        ),

        "dry_spell_count": len(dry_spells),

        "longest_dry_spell_days": max(
            (spell["days"] for spell in dry_spells),
            default=0,
        ),
    }
