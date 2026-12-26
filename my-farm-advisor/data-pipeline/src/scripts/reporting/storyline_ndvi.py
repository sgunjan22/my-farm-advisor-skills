"""
Extract field-level Sentinel-2 NDVI time series.

Assignment 3: Field-Season Weather & NDVI Storylines.
"""

import argparse
import re

from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio

from rasterio.mask import mask
from rasterio.features import geometry_mask


def extract_ndvi(
    farm,
    field_id,
    year,
    min_valid_pct=70.0,
):

    farm = Path(farm)

    inventory = pd.read_csv(
        farm / "manifests/field-inventory.csv",
        dtype=str,
    )

    selected = inventory.loc[
        inventory["field_id"] == str(field_id)
    ]

    if len(selected) != 1:
        raise ValueError("Expected exactly one field")

    field_slug = selected.iloc[0]["field_slug"]

    boundary = gpd.read_file(
        farm / "boundary/field_boundaries.geojson"
    )

    field = boundary.loc[
        boundary["field_id"].astype(str) == str(field_id)
    ]

    if len(field) != 1:
        raise ValueError("Field boundary not found")

    if not field.geometry.is_valid.all():
        raise ValueError("Invalid field geometry")

    ndvi_dir = (
        farm / "fields" / field_slug
        / "satellite/sentinel" / str(year)
    )

    files = sorted(
        ndvi_dir.rglob("*_ndvi.tif")
    )

    if not files:
        raise FileNotFoundError(
            f"No NDVI rasters found for {year}"
        )

    records = []

    for path in files:

        match = re.search(
            r"sentinel_(\d{8})_ndvi",
            path.name,
        )

        if not match:
            continue

        date = pd.to_datetime(
            match.group(1),
            format="%Y%m%d",
        )

        if date.year != year:
            continue

        with rasterio.open(path) as src:

            if src.crs is None:
                raise ValueError(
                    f"Missing raster CRS: {path}"
                )

            geometry = [
                field.to_crs(src.crs).geometry.iloc[0]
            ]

            image, transform = mask(
                src,
                geometry,
                crop=True,
                filled=False,
            )

            band = image[0]

            inside = geometry_mask(
                geometry,
                out_shape=band.shape,
                transform=transform,
                invert=True,
            )

            values = np.asarray(
                band.data,
                dtype=float,
            )

            valid = (
                inside
                & ~np.ma.getmaskarray(band)
                & np.isfinite(values)
                & (values >= -1)
                & (values <= 1)
            )

            total_pixels = int(inside.sum())

            valid_pixels = int(valid.sum())

            valid_pct = (
                100 * valid_pixels / total_pixels
                if total_pixels else 0.0
            )

            pixels = values[valid]

            record = {
                "field_id": field_id,
                "year": year,
                "date": date,
                "ndvi_mean": (
                    float(pixels.mean())
                    if pixels.size else np.nan
                ),
                "ndvi_median": (
                    float(np.median(pixels))
                    if pixels.size else np.nan
                ),
                "ndvi_min": (
                    float(pixels.min())
                    if pixels.size else np.nan
                ),
                "ndvi_max": (
                    float(pixels.max())
                    if pixels.size else np.nan
                ),
                "ndvi_std": (
                    float(pixels.std())
                    if pixels.size else np.nan
                ),
                "valid_pixels": valid_pixels,
                "total_field_pixels": total_pixels,
                "valid_pct": valid_pct,
                "source": "Sentinel-2",
                "quality_flag": (
                    "usable"
                    if valid_pixels > 0
                    and valid_pct >= min_valid_pct
                    else "low_coverage"
                ),
            }

            records.append(record)

            print(
                f"{date:%Y-%m-%d} | "
                f"NDVI: {record['ndvi_mean']:.4f} | "
                f"Coverage: {valid_pct:.2f}% | "
                f"{record['quality_flag']}"
            )

    if not records:
        raise ValueError("No dated NDVI observations")

    result = pd.DataFrame(records)

    result = result.sort_values(
        "date"
    ).reset_index(drop=True)

    if result["date"].duplicated().any():
        raise ValueError("Duplicate NDVI dates")

    result["gap_days"] = (
        result["date"].diff().dt.days
    )

    usable = result.loc[
        result["quality_flag"] == "usable"
    ]

    max_gap = usable["date"].diff().dt.days.max()

    print("\n===== QUALITY SUMMARY =====")
    print(result["quality_flag"].value_counts())
    print("Maximum usable observation gap:", max_gap)

    output = (
        farm / "derived/tables"
        / f"{field_slug}_{year}_sentinel_ndvi.csv"
    )

    output.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    result.to_csv(output, index=False)

    print("Saved:", output)

    return result


def main():

    parser = argparse.ArgumentParser(
        description="Extract field-level NDVI statistics"
    )

    parser.add_argument("--farm", required=True)
    parser.add_argument("--field-id", required=True)
    parser.add_argument("--year", type=int, required=True)
    parser.add_argument(
        "--min-valid-pct",
        type=float,
        default=70.0,
    )

    args = parser.parse_args()

    extract_ndvi(
        farm=args.farm,
        field_id=args.field_id,
        year=args.year,
        min_valid_pct=args.min_valid_pct,
    )


if __name__ == "__main__":
    main()
