
import argparse
import math
import time
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import urlopen

import geopandas as gpd
import rasterio
from pyproj import CRS


PROPERTIES = {
    "phh2o": "Soil pH",
    "soc": "Soil organic carbon",
    "sand": "Sand content",
    "silt": "Silt content",
    "clay": "Clay content",
    "bdod": "Bulk density",
}

DEPTHS = ["0-5cm", "5-15cm", "15-30cm"]

CRS_SOIL = CRS.from_proj4(
    "+proj=igh +datum=WGS84 +units=m +no_defs"
)

BASE_URL = "https://maps.isric.org/mapserv?"


def download_layers(field_path):

    boundary = gpd.read_file(
        field_path / "boundary/field_boundary.geojson"
    ).to_crs(CRS_SOIL)

    output_dir = field_path / "soil/soilgrids"
    output_dir.mkdir(parents=True, exist_ok=True)

    minx, miny, maxx, maxy = boundary.total_bounds

    # Align buffered bounds to native 250 m grid
    minx = math.floor((minx - 250) / 250) * 250
    miny = math.floor((miny - 250) / 250) * 250
    maxx = math.ceil((maxx + 250) / 250) * 250
    maxy = math.ceil((maxy + 250) / 250) * 250

    success = []
    failed = []

    for prop, label in PROPERTIES.items():
        for depth in DEPTHS:

            coverage = f"{prop}_{depth}_mean"
            output = output_dir / f"{coverage}.tif"

            print(f"\nDownloading {label}: {depth}")

            params = [
                ("map", f"/map/{prop}.map"),
                ("SERVICE", "WCS"),
                ("VERSION", "2.0.1"),
                ("REQUEST", "GetCoverage"),
                ("COVERAGEID", coverage),
                ("SUBSET", f"x({minx},{maxx})"),
                ("SUBSET", f"y({miny},{maxy})"),
                ("FORMAT", "image/tiff"),
            ]

            url = BASE_URL + urlencode(params)
            temp = output.with_suffix(".tmp.tif")

            try:
                with urlopen(url, timeout=60) as response:
                    data = response.read()

                if data[:4] not in (
                    b"II\x2a\x00",
                    b"MM\x00\x2a",
                    b"II\x2b\x00",
                    b"MM\x00\x2b",
                ):
                    raise ValueError(
                        data[:500].decode(errors="replace")
                    )

                temp.write_bytes(data)

                with rasterio.open(temp) as src:
                    values = src.read(1, masked=True).compressed()

                    if not values.size:
                        raise ValueError("No valid raster pixels")

                    if src.crs is None:
                        raise ValueError("Missing raster CRS")

                    print("Shape:", src.shape)
                    print("Resolution:", src.res)
                    print("Raw minimum:", values.min())
                    print("Raw maximum:", values.max())

                temp.replace(output)
                success.append(coverage)

                print("SUCCESS:", output.name)

            except Exception as exc:
                temp.unlink(missing_ok=True)
                failed.append(coverage)
                print("FAILED:", exc)

            time.sleep(1)

    print("\n--- DOWNLOAD SUMMARY ---")
    print("Successful layers:", len(success))
    print("Failed layers:", len(failed))

    for item in failed:
        print("Missing:", item)

    print("Output directory:", output_dir)

    return len(failed)


if __name__ == "__main__":

    parser = argparse.ArgumentParser(
        description="Download SoilGrids field-level rasters"
    )

    parser.add_argument(
        "--field-path",
        required=True,
        type=Path
    )

    args = parser.parse_args()

    raise SystemExit(
        1 if download_layers(args.field_path) else 0
    )
