---
name: grower-web-map
description: Generate a lightweight interactive Leaflet web map for every farm and field of a grower, using the actual pipeline field polygons over an Esri World Imagery basemap, with click-through metadata and a per-field zoom list.
version: 1.0.0
author: Boreal Bytes
tags: [web-map, leaflet, grower, fields, geojson, interactive, satellite]
---

# Workflow: grower-web-map

## Description

Turn the canonical grower tree produced by the data pipeline into one
self-contained HTML map per grower:

- Actual downloaded field polygons from
  `growers/<grower>/farms/<farm>/boundary/field_boundaries.geojson`
- Esri World Imagery basemap (keyless XYZ tiles) with an optional
  OpenStreetMap streets toggle
- All farms and all fields for the grower, with zoom/pan and fit-to-fields
- Click a field for grower, farm, field name, field ID, acres, crop, county
- A sidebar field list that zooms to a field and opens its popup

The HTML embeds only compact GeoJSON (coordinates rounded to 6 decimals), never
imagery or rasters. A six-field grower is typically tens of kilobytes.

## When to use this workflow

- Share a grower-level field map with a collaborator as one HTML file
- Visually check that every seeded farm and field landed where expected
- Give a grower a clickable inventory without a GIS install
- Provide a starting point for field selection or scouting prep

## Prerequisites

- An installed data-pipeline runtime with at least one grower, for example:
  - `growers/<grower>/grower.json`
  - `growers/<grower>/farms/<farm>/farm.json`
  - `growers/<grower>/farms/<farm>/boundary/field_boundaries.geojson`
  - `growers/<grower>/farms/<farm>/fields/<field>/field.json`
- `DATA_PIPELINE_DATA_ROOT` set (or pass `--data-root`)
- A browser with internet access for the Leaflet CDN and basemap tiles

The generator itself uses only the Python standard library.

## Install into a runtime

The subskill lives outside the copied pipeline `src/`, so it survives
`install.sh --force-refresh`. Copy it beside `src/`:

```bash
mkdir -p "$DATA_PIPELINE_DATA_ROOT/data-pipeline/skills"
cp -a my-farm-advisor/data-pipeline/grower-web-map \
      "$DATA_PIPELINE_DATA_ROOT/data-pipeline/skills/"
```

## Run

```bash
export DATA_PIPELINE_DATA_ROOT="${DATA_PIPELINE_DATA_ROOT:-$HOME/my-farm-advisor-runtime}"

"$DATA_PIPELINE_DATA_ROOT/data-pipeline/.venv/bin/python" \
  "$DATA_PIPELINE_DATA_ROOT/data-pipeline/skills/grower-web-map/src/grower_web_map.py" \
  --all-growers
```

One grower at a time (repeatable flag):

```bash
"$DATA_PIPELINE_DATA_ROOT/data-pipeline/.venv/bin/python" \
  "$DATA_PIPELINE_DATA_ROOT/data-pipeline/skills/grower-web-map/src/grower_web_map.py" \
  --grower-slug il-grower --grower-slug ia-grower
```

Imagery-only basemap (no streets toggle):

```bash
... --grower-slug il-grower --basemap esri
```

## Outputs

| Path | Contents |
|---|---|
| `growers/<grower>/derived/reports/<grower>_map.html` | Interactive map |
| `growers/<grower>/manifests/grower_web_map.json` | Provenance: inputs (`*_rel`), output sha256/size, farm and field counts, basemap, skipped farms |

Open the HTML directly in a browser, or serve it:

```bash
python3 -m http.server 8000 \
  --directory "$DATA_PIPELINE_DATA_ROOT/data-pipeline/growers/il-grower/derived/reports"
```

## Data contract

- Farms come from every directory under `growers/<grower>/farms/`.
- Farm names prefer `farm.json` `display_name`, then
  `manifests/pipeline_schedule.json`, then the slug.
- Field names prefer `field.json` `display_name`; OSM IDs of the form
  `osm-<digits>` display as `Field <digits>`.
- Area, crop, and county come from the boundary feature properties written by
  the bootstrap step.
- If the aggregate farm boundary is missing, each
  `fields/<field>/boundary/field_boundary.geojson` is used instead. A farm with
  no polygons is skipped and recorded in `skipped_farms`.
- The map derives location from boundary `state_fips`/`county_name`, so stale
  `farm.json` state metadata cannot move a field.

## Basemap and attribution

- Tiles: Esri World Imagery
  (`server.arcgisonline.com/.../World_Imagery/MapServer/tile/{z}/{y}/{x}`),
  anonymous and keyless, credited as
  `Imagery © Esri, Maxar, Earthstar Geographics`.
- Leaflet 1.9.4 loads from `unpkg.com`.
- Both need internet access; the field geometry and metadata are local.

## Validation

```bash
python3 -m py_compile my-farm-advisor/data-pipeline/grower-web-map/src/grower_web_map.py
./scripts/validate.sh
```

After a run, confirm each grower HTML contains its field IDs, the farm name,
and the `World_Imagery` tile URL, and that `node --check` accepts the inline
script. See [`examples/README.md`](examples/README.md).

## Related

- Data-pipeline runtime setup: [`../README.md`](../README.md)
- Canonical runtime paths: [`../src/scripts/lib/paths.py`](../src/scripts/lib/paths.py)
- Field boundary ingestion: [`../../field-management/field-boundaries/GUIDE.md`](../../field-management/field-boundaries/GUIDE.md)
