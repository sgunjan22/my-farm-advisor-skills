"""Run the grower-level row crop intelligence dashboard."""

import argparse
import subprocess
import sys
from pathlib import Path


def main():

    parser = argparse.ArgumentParser(
        description="Generate a grower-level crop dashboard"
    )

    parser.add_argument(
        "--runtime",
        required=True,
        type=Path,
        help="Data pipeline runtime directory"
    )

    parser.add_argument(
        "--grower",
        required=True,
        help="Registered grower ID"
    )

    parser.add_argument(
        "--season-summary",
        required=True,
        type=Path,
        help="Integrated seasonal metrics CSV"
    )

    parser.add_argument(
        "--output",
        required=True,
        type=Path,
        help="Dashboard output directory"
    )

    args = parser.parse_args()

    runtime = args.runtime.resolve()
    output = args.output.resolve()
    summary = args.season_summary.resolve()

    src = Path(__file__).resolve().parent

    grower_path = runtime / "growers" / args.grower

    if not grower_path.is_dir():
        parser.error(
            f"Grower not found: {grower_path}"
        )

    if not summary.is_file():
        parser.error(
            f"Season summary not found: {summary}"
        )

    output.mkdir(parents=True, exist_ok=True)

    print("=" * 60, flush=True)
    print("ROW CROP INTELLIGENCE DASHBOARD", flush=True)
    print("=" * 60, flush=True)
    print(f"Grower: {args.grower}", flush=True)
    print(f"Runtime: {runtime}", flush=True)
    print(f"Output: {output}", flush=True)


    print("\nSTEP 0: Preparing SoilGrids data", flush=True)

    subprocess.run(
        [
            sys.executable,
            str(src / "prepare_grower_soil.py"),
            "--runtime", str(runtime),
            "--grower", args.grower,
            "--output", str(output)
        ],
        check=True
    )

    print("\nSTEP 1: Preparing integrated data", flush=True)

    subprocess.run(
        [
            sys.executable,
            str(src / "prepare_dashboard_data.py"),
            "--runtime", str(runtime),
            "--grower", args.grower,
            "--season-summary", str(summary),
            "--output", str(output)
        ],
        check=True
    )

    print("\nSTEP 2: Generating dashboard", flush=True)

    dashboard = output / "row_crop_dashboard.html"

    subprocess.run(
        [
            sys.executable,
            str(src / "generate_dashboard.py"),
            "--data-dir", str(output),
            "--output", str(dashboard)
        ],
        check=True
    )

    if not dashboard.is_file():
        raise RuntimeError("Dashboard output was not created")

    print("\n" + "=" * 60)
    print("DASHBOARD WORKFLOW COMPLETED")
    print("=" * 60)
    print(f"Dashboard: {dashboard}")
    print(f"Size: {dashboard.stat().st_size / 1e6:.2f} MB")


if __name__ == "__main__":
    main()
