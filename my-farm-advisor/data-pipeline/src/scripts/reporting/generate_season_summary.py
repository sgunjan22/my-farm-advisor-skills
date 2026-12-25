"""
Generate a multi-year field-season analytical summary.

Assignment 3: Field-Season Weather & NDVI Storylines.
"""

import argparse
from pathlib import Path

import pandas as pd

from storyline_data import load_field_season
from storyline_metrics import calculate_summary


def generate_summary(farm, field_id, years):

    records = []

    for year in years:

        print(f"Processing {year}...")

        data = load_field_season(
            farm=farm,
            field_id=field_id,
            year=year,
        )

        weather = data["weather"]
        ndvi = data["ndvi"]

        metrics = calculate_summary(weather)

        usable = ndvi.loc[
            ndvi["quality_flag"] == "usable"
        ].sort_values("date")

        peak = usable["ndvi_mean"].max()

        peak_date = (
            usable.loc[
                usable["ndvi_mean"].idxmax(), "date"
            ]
            if not usable.empty else None
        )

        records.append({
            "field_id": field_id,
            "year": year,
            "dominant_crop": data["crop"],
            "dominant_crop_pct": data["crop_pct"],
            "mixed_crop": data["mixed_crop"],
            **metrics,
            "ndvi_observations": len(ndvi),
            "usable_ndvi": len(usable),
            "rejected_ndvi": len(ndvi) - len(usable),
            "observed_peak_ndvi": peak,
            "observed_peak_date": peak_date,
            "mean_observed_ndvi": usable["ndvi_mean"].mean(),
            "max_ndvi_gap_days": data["max_ndvi_gap"],
        })

    return pd.DataFrame(records).round(3)


def main():

    parser = argparse.ArgumentParser(
        description="Generate multi-year season summary"
    )

    parser.add_argument("--farm", required=True)
    parser.add_argument("--field-id", required=True)
    parser.add_argument(
        "--years",
        nargs="+",
        type=int,
        required=True,
    )
    parser.add_argument("--output-dir", required=True)

    args = parser.parse_args()

    summary = generate_summary(
        farm=args.farm,
        field_id=args.field_id,
        years=args.years,
    )

    output_dir = Path(args.output_dir)

    output_dir.mkdir(
        parents=True,
        exist_ok=True,
    )

    output = output_dir / "five_year_season_summary.csv"

    summary.to_csv(output, index=False)

    print("\n===== FIVE-YEAR SEASON SUMMARY =====")
    print(summary.T.to_string())

    print("\nSaved:", output)


if __name__ == "__main__":
    main()
