
import argparse
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio
from shapely.geometry import Polygon


PROPERTIES = {
    "phh2o": ("soil_ph", 10, "pH", 0, 14),
    "soc": ("soil_organic_carbon", 10, "g/kg", 0, 1000),
    "sand": ("sand", 10, "%", 0, 100),
    "silt": ("silt", 10, "%", 0, 100),
    "clay": ("clay", 10, "%", 0, 100),
    "bdod": ("bulk_density", 100, "g/cm3", 0, 3),
}

DEPTHS = {
    "0-5cm": 5,
    "5-15cm": 10,
    "15-30cm": 15,
}


def calculate_statistics(raster_path, boundary, divisor,
                         lower, upper):

    with rasterio.open(raster_path) as src:

        if src.crs is None:
            raise ValueError(f"Missing CRS: {raster_path}")

        field = boundary.to_crs(src.crs).geometry.union_all()

        values = src.read(1, masked=True)
        mask = np.ma.getmaskarray(values)

        observations = []
        weights = []

        for row in range(src.height):
            for col in range(src.width):

                if mask[row, col]:
                    continue

                value = float(values[row, col]) / divisor

                if not np.isfinite(value):
                    continue

                if not lower <= value <= upper:
                    continue

                pixel = Polygon([
                    src.transform * (col, row),
                    src.transform * (col + 1, row),
                    src.transform * (col + 1, row + 1),
                    src.transform * (col, row + 1),
                ])

                area = pixel.intersection(field).area

                if area > 0:
                    observations.append(value)
                    weights.append(area)

        if not observations:
            raise ValueError(
                f"No valid intersecting pixels: {raster_path}"
            )

        coverage = 100 * sum(weights) / field.area

        return {
            "mean": np.average(observations, weights=weights),
            "minimum": min(observations),
            "maximum": max(observations),
            "intersecting_pixels": len(observations),
            "field_coverage_pct": coverage,
        }


def prepare_soil_data(field_path, output_dir):

    boundary = gpd.read_file(
        field_path / "boundary/field_boundary.geojson"
    )

    field_id = str(
        boundary.iloc[0].get("field_id", field_path.name)
    )

    soil_dir = field_path / "soil/soilgrids"

    output_dir.mkdir(parents=True, exist_ok=True)

    records = []

    for prop, settings in PROPERTIES.items():

        name, divisor, unit, lower, upper = settings

        for depth, thickness in DEPTHS.items():

            raster_path = soil_dir / f"{prop}_{depth}_mean.tif"

            if not raster_path.exists():
                raise FileNotFoundError(raster_path)

            stats = calculate_statistics(
                raster_path,
                boundary,
                divisor,
                lower,
                upper,
            )

            records.append({
                "field_id": field_id,
                "property": name,
                "depth": depth,
                "thickness_cm": thickness,
                "unit": unit,
                "source": "ISRIC SoilGrids",
                **stats,
            })

            print(
                f"{name:25} {depth:10} "
                f"mean={stats['mean']:.3f} {unit} "
                f"coverage={stats['field_coverage_pct']:.1f}%"
            )

    profile = pd.DataFrame(records)

    profile.to_csv(
        output_dir / "soilgrids_depth_profile.csv",
        index=False
    )

    summary = {
        "field_id": field_id,
        "soil_source": "ISRIC SoilGrids",
        "soil_depth_cm": "0-30",
        "soil_native_resolution_m": 250,
    }

    for name, group in profile.groupby("property"):

        if (
            len(group) != 3
            or group["field_coverage_pct"].min() < 95
        ):
            summary[f"soilgrids_{name}_0_30cm"] = np.nan

            print(f"WARNING: Incomplete coverage for {name}")

            continue

        weighted_mean = np.average(
            group["mean"],
            weights=group["thickness_cm"]
        )

        summary[f"soilgrids_{name}_0_30cm"] = round(
            float(weighted_mean), 3
        )

    summary["soil_minimum_coverage_pct"] = round(
        float(profile["field_coverage_pct"].min()), 2
    )

    texture_columns = [
        "soilgrids_sand_0_30cm",
        "soilgrids_silt_0_30cm",
        "soilgrids_clay_0_30cm",
    ]

    texture_total = sum(
        summary.get(column, np.nan)
        for column in texture_columns
    )

    summary["soil_texture_total_pct"] = round(
        float(texture_total), 2
    )

    if not 95 <= texture_total <= 105:
        print("WARNING: Review soil texture consistency.")

    summary_df = pd.DataFrame([summary])

    summary_df.to_csv(
        output_dir / "soilgrids_field_summary.csv",
        index=False
    )

    print("\n--- FIELD SOIL SUMMARY ---")

    for key, value in summary.items():
        print(f"{key}: {value}")

    print("\nDepth profile records:", len(profile))
    print("Field summary records:", len(summary_df))
    print("Output directory:", output_dir)


if __name__ == "__main__":

    parser = argparse.ArgumentParser(
        description="Prepare field-level SoilGrids statistics"
    )

    parser.add_argument(
        "--field-path", required=True, type=Path
    )

    parser.add_argument(
        "--output", required=True, type=Path
    )

    args = parser.parse_args()

    prepare_soil_data(args.field_path, args.output)
