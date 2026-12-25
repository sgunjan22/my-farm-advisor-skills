
"""Prepare SoilGrids data for all registered grower fields."""

import argparse
import tempfile
from pathlib import Path

import pandas as pd

from prepare_dashboard_data import discover_fields
from prepare_soilgrids_data import prepare_soil_data


def prepare_grower_soil(runtime, grower, output):

    fields = discover_fields(runtime, grower)

    output.mkdir(parents=True, exist_ok=True)

    summaries = []
    profiles = []

    for field in fields:

        field_path = Path(field["field_path"])
        soil_dir = field_path / "soil/soilgrids"

        if not soil_dir.exists():
            print(f"No SoilGrids data: {field_path.name}")
            continue

        print(f"\nProcessing soil: {field_path.name}")

        try:
            with tempfile.TemporaryDirectory() as tmp:

                tmp_path = Path(tmp)

                prepare_soil_data(field_path, tmp_path)

                summary = pd.read_csv(
                    tmp_path / "soilgrids_field_summary.csv"
                )

                profile = pd.read_csv(
                    tmp_path / "soilgrids_depth_profile.csv"
                )

                summary["field_id"] = field["field_id"]
                profile["field_id"] = field["field_id"]

                summaries.append(summary)
                profiles.append(profile)

        except (FileNotFoundError, ValueError) as exc:
            print(f"WARNING: Soil processing skipped: {exc}")

    datasets = [
        ("soilgrids_field_summary.csv", summaries),
        ("soilgrids_depth_profile.csv", profiles),
    ]

    for filename, records in datasets:

        destination = output / filename

        if records:
            combined = pd.concat(records, ignore_index=True)
            combined.to_csv(destination, index=False)

            print(f"Saved {filename}: {len(combined)} records")

        else:
            destination.unlink(missing_ok=True)
            print(f"No available data for {filename}")

    print("\nGrower soil preparation complete.")
    print("Fields with soil data:", len(summaries))


if __name__ == "__main__":

    parser = argparse.ArgumentParser()

    parser.add_argument("--runtime", required=True, type=Path)
    parser.add_argument("--grower", required=True)
    parser.add_argument("--output", required=True, type=Path)

    args = parser.parse_args()

    prepare_grower_soil(
        args.runtime,
        args.grower,
        args.output
    )
