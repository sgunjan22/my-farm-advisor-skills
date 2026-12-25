"""Prepare integrated grower-level agricultural dashboard data."""

from pathlib import Path
import argparse
import pandas as pd
import geopandas as gpd


def discover_fields(runtime, grower):
    """Discover all registered fields belonging to a grower."""

    grower_path = runtime / "growers" / grower

    if not grower_path.exists():
        raise FileNotFoundError(grower_path)

    records = []

    for farm in sorted((grower_path / "farms").glob("*")):

        inventory = farm / "manifests/field-inventory.csv"

        if not inventory.exists():
            continue

        fields = pd.read_csv(inventory, dtype=str)

        for _, row in fields.iterrows():

            field_path = (
                farm / "fields" / row["field_slug"]
            )

            records.append({
                "grower": grower,
                "farm": farm.name,
                "field_id": row["field_id"],
                "field_slug": row["field_slug"],
                "field_path": field_path
            })

    if not records:
        raise ValueError("No registered fields found.")

    return records


def load_boundaries(fields):
    """Load field polygons in WGS84."""

    frames = []

    for field in fields:

        path = (
            field["field_path"]
            / "boundary/field_boundary.geojson"
        )

        if not path.exists():
            raise FileNotFoundError(path)

        gdf = gpd.read_file(path).to_crs("EPSG:4326")

        if gdf.empty:
            raise ValueError(f"Empty boundary: {path}")

        gdf["field_id"] = field["field_id"]
        gdf["farm"] = field["farm"]
        gdf["grower"] = field["grower"]

        if "area_acres" not in gdf.columns:
            gdf["area_acres"] = (
                gdf.to_crs("EPSG:6933").geometry.area
                / 4046.8564224
            )

        frames.append(gdf)

    return gpd.GeoDataFrame(
        pd.concat(frames, ignore_index=True),
        geometry="geometry",
        crs="EPSG:4326"
    )


def load_weather(fields):
    """Load daily weather for all available fields."""

    frames = []

    for field in fields:

        path = (
            field["field_path"]
            / "weather/daily_weather.csv"
        )

        if not path.exists():
            print("Missing weather:", field["field_id"])
            continue

        df = pd.read_csv(path)

        df["field_id"] = field["field_id"]
        df["farm"] = field["farm"]
        df["date"] = pd.to_datetime(
            df["date"], errors="coerce"
        )

        df = df.dropna(subset=["date"])

        for col in [
            "T2M", "T2M_MAX", "T2M_MIN",
            "PRECTOTCORR"
        ]:
            df[col] = pd.to_numeric(
                df[col], errors="coerce"
            )
            df[col] = df[col].replace(-999, float("nan"))

        df["year"] = df["date"].dt.year
        df["month"] = df["date"].dt.month

        frames.append(df)

    if not frames:
        return pd.DataFrame()

    return pd.concat(frames, ignore_index=True)


def load_season_summary(fields, summary_path):
    """Reuse validated field-season metrics."""

    if not summary_path.exists():
        raise FileNotFoundError(summary_path)

    summary = pd.read_csv(summary_path)

    ids = {f["field_id"] for f in fields}

    summary = summary[
        summary["field_id"].isin(ids)
    ].copy()

    if summary.duplicated(["field_id", "year"]).any():
        raise ValueError("Duplicate field-season records.")

    summary["year"] = summary["year"].astype(int)

    summary["ndvi_usable_pct"] = (
        100 * summary["usable_ndvi"]
        / summary["ndvi_observations"].replace(0, float("nan"))
    )

    return summary


def load_soil(soil_path, fields):
    """Load available SSURGO attributes without inventing values."""

    if not soil_path.exists() or soil_path.stat().st_size == 0:
        return pd.DataFrame()

    try:
        soil = pd.read_csv(soil_path)
    except pd.errors.EmptyDataError:
        return pd.DataFrame()

    if soil.empty or "field_id" not in soil.columns:
        return pd.DataFrame()

    ids = {f["field_id"] for f in fields}

    return soil[soil["field_id"].isin(ids)].copy()


def prepare_data(runtime, grower, summary_path, output):

    output.mkdir(parents=True, exist_ok=True)

    fields = discover_fields(runtime, grower)
    boundaries = load_boundaries(fields)
    weather = load_weather(fields)
    seasons = load_season_summary(fields, summary_path)
    soil = load_soil(output / "soil_data.csv", fields)

    field_metadata = (
        boundaries.groupby("field_id", as_index=False)
        .agg(
            area_acres=("area_acres", "sum"),
            farm=("farm", "first"),
            grower=("grower", "first")
        )
    )

    # Retain fields even if seasonal observations are missing.
    integrated = field_metadata.merge(
        seasons,
        on="field_id",
        how="left",
        validate="one_to_many"
    )

    # Soil component statistics are descriptive,
    # not area-weighted field estimates.
    if not soil.empty:

        soil_columns = [
            c for c in ["om_r", "ph1to1h2o_r", "awc_r"]
            if c in soil.columns
        ]

        if soil_columns:

            for col in soil_columns:
                soil[col] = pd.to_numeric(
                    soil[col], errors="coerce"
                )

            soil_summary = (
                soil.groupby("field_id")[soil_columns]
                .median()
                .add_prefix("soil_component_median_")
                .reset_index()
            )

            integrated = integrated.merge(
                soil_summary,
                on="field_id",
                how="left",
                validate="many_to_one"
            )

    boundaries.to_file(
        output / "field_boundaries.geojson",
        driver="GeoJSON"
    )

    weather.to_csv(
        output / "daily_weather.csv", index=False
    )


    # Integrate static SoilGrids field characteristics.
    soilgrids_path = output / "soilgrids_field_summary.csv"

    if soilgrids_path.exists():
        soilgrids = pd.read_csv(soilgrids_path)

        if not soilgrids.empty:
            integrated = integrated.merge(
                soilgrids,
                on="field_id",
                how="left",
                validate="many_to_one"
            )

            print("SoilGrids fields:", len(soilgrids))

    integrated.to_csv(
        output / "integrated_field_summary.csv",
        index=False
    )

    print("\n=== DATA INTEGRATION SUMMARY ===")
    print("Grower:", grower)
    print("Registered fields:", len(fields))
    print("Total acres:", round(
        field_metadata["area_acres"].sum(), 2
    ))
    print("Weather records:", len(weather))
    print("Season records:", len(seasons))
    print("SSURGO records:", len(soil))
    print("Integrated records:", len(integrated))

    missing = set(field_metadata["field_id"]) - set(
        seasons["field_id"]
    )

    print("Fields without seasonal metrics:", sorted(missing))

    print("\nOutput directory:", output)

    return integrated


if __name__ == "__main__":

    parser = argparse.ArgumentParser()

    parser.add_argument("--runtime", required=True, type=Path)
    parser.add_argument("--grower", required=True)
    parser.add_argument("--season-summary", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)

    args = parser.parse_args()

    prepare_data(
        args.runtime,
        args.grower,
        args.season_summary,
        args.output
    )
