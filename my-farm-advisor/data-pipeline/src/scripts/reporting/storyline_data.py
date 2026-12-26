"""
Data loading and validation for field-season storylines.
Assignment 3
"""

from pathlib import Path

import pandas as pd
import numpy as np

from storyline_metrics import prepare_weather


def load_field_season(
    farm,
    field_id,
    year,
    start_month_day="03-01",
    end_month_day="11-30",
    base_temp=10.0,
    min_valid_pct=70.0,
):
    """Load weather, CDL and NDVI for one field-year."""

    farm = Path(farm)

    inventory = pd.read_csv(
        farm / "manifests/field-inventory.csv",
        dtype=str,
    )

    selected = inventory.loc[
        inventory["field_id"] == str(field_id)
    ]

    if len(selected) != 1:
        raise ValueError(
            "Expected one matching field inventory record"
        )

    field_slug = selected.iloc[0]["field_slug"]

    weather_path = (
        farm / "fields" / field_slug
        / "weather/daily_weather.csv"
    )

    ndvi_path = (
        farm / "derived/tables"
        / f"{field_slug}_{year}_sentinel_ndvi.csv"
    )

    cdl_files = sorted(
        (farm / "derived/tables").glob(
            f"*_{year}_cdl.csv"
        )
    )

    if len(cdl_files) != 1:
        raise ValueError(
            f"Expected one CDL table for {year}; "
            f"found {len(cdl_files)}"
        )

    cdl_path = cdl_files[0]

    for path in [weather_path, ndvi_path, cdl_path]:

        if not path.exists():
            raise FileNotFoundError(path)

    # Daily weather
    weather = prepare_weather(
        pd.read_csv(weather_path),
        field_id=field_id,
        year=year,
        start_month_day=start_month_day,
        end_month_day=end_month_day,
        base_temp=base_temp,
    )

    # Annual crop composition
    cdl = pd.read_csv(cdl_path)

    cdl = cdl.loc[
        (cdl["field_id"].astype(str) == str(field_id))
        & (cdl["year"] == year)
    ].copy()

    if cdl.empty:
        raise ValueError("No matching CDL crop records")

    cdl["pct"] = pd.to_numeric(
        cdl["pct"], errors="raise"
    )

    if not cdl["pct"].between(0, 100).all():
        raise ValueError("Invalid CDL percentages")

    cdl = cdl.sort_values(
        "pct", ascending=False
    ).reset_index(drop=True)

    crop = cdl.iloc[0]["crop_name"]

    crop_pct = float(cdl.iloc[0]["pct"])

    # Satellite observations
    ndvi = pd.read_csv(ndvi_path)

    ndvi = ndvi.loc[
        (ndvi["field_id"].astype(str) == str(field_id))
        & (ndvi["year"] == year)
    ].copy()

    ndvi["date"] = pd.to_datetime(
        ndvi["date"], errors="coerce"
    )

    if ndvi["date"].isna().any():
        raise ValueError("Invalid NDVI dates")

    ndvi = ndvi.loc[
        ndvi["date"].between(
            weather["date"].min(),
            weather["date"].max(),
        )
    ].sort_values("date").reset_index(drop=True)

    if ndvi["date"].duplicated().any():
        raise ValueError("Duplicate NDVI observation dates")

    for col in ["ndvi_mean", "valid_pct"]:

        ndvi[col] = pd.to_numeric(
            ndvi[col], errors="coerce"
        )

    if not ndvi["valid_pct"].between(0, 100).all():
        raise ValueError("Invalid NDVI coverage percentage")

    ndvi["usable"] = (
        ndvi["valid_pct"].ge(min_valid_pct)
        & ndvi["ndvi_mean"].between(-1, 1)
    )

    ndvi["plot_ndvi"] = ndvi["ndvi_mean"].where(
        ndvi["usable"]
    )

    usable = ndvi.loc[ndvi["usable"]].copy()

    usable_gaps = usable["date"].diff().dt.days

    max_gap = (
        int(usable_gaps.max())
        if usable_gaps.notna().any()
        else None
    )

    # Align satellite dates to daily weather.
    # Preserve the full daily weather series.
    aligned = weather.merge(
        ndvi[
            [
                "date",
                "ndvi_mean",
                "valid_pct",
                "usable",
                "plot_ndvi",
            ]
        ],
        on="date",
        how="left",
        validate="one_to_one",
    )

    return {
        "field_id": field_id,
        "field_slug": field_slug,
        "year": year,
        "crop": crop,
        "crop_pct": crop_pct,
        "mixed_crop": crop_pct < 80,
        "cdl": cdl,
        "weather": weather,
        "ndvi": ndvi,
        "aligned": aligned,
        "base_temp": base_temp,
        "usable_count": int(ndvi["usable"].sum()),
        "rejected_count": int((~ndvi["usable"]).sum()),
        "max_ndvi_gap": max_gap,
        "paths": {
            "weather": weather_path,
            "cdl": cdl_path,
            "ndvi": ndvi_path,
        },
    }
