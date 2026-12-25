# Row Crop Intelligence Data Dashboard

## Project overview

The Row Crop Intelligence Dashboard is a reusable
grower-level agricultural analytics workflow developed
for the final project.

It integrates field boundaries, historical weather,
crop composition, satellite-derived vegetation metrics
and sustainability indicators into an interactive
Plotly dashboard.

The workflow reuses data and analytical outputs from
Assignments 1-3.

## Features

- Automatic discovery of registered grower farms and fields
- Integrated field-season analytical dataset
- Grower-level KPI summary
- Interactive geospatial field map
- Multi-season NDVI analysis
- Rainfall and vegetation relationship analysis
- Weather and environmental stress visualization
- Crop composition analysis
- Satellite observation quality assessment
- Heavy-rain exposure sustainability indicator
- Automated agricultural decision-support insights

## Dependencies

- Python
- pandas
- geopandas
- plotly
- shapely

Install dependencies if required:

    pip install -r requirements.txt

The existing data-pipeline virtual environment can
also be reused.

## Run the dashboard

From the my-farm-advisor/data-pipeline directory:

    python ../row-crop-intelligence-dashboard/src/run_dashboard.py \
      --runtime /workspaces/my-farm-advisor-runtime/data-pipeline \
      --grower assignment3-grower \
      --season-summary /workspaces/my-farm-advisor-runtime/data-pipeline/outputs/assignment-3/five_year_season_summary.csv \
      --output /workspaces/my-farm-advisor-runtime/data-pipeline/outputs/final-project

## Input parameters

| Parameter | Description |
|---|---|
| --runtime | Data pipeline runtime directory |
| --grower | Registered grower identifier |
| --season-summary | Precomputed field-season metrics CSV |
| --output | Output directory |

The seasonal summary should contain records for all
registered fields to be included in the seasonal analysis.

## Generated outputs

- daily_weather.csv
- field_boundaries.geojson
- integrated_field_summary.csv
- row_crop_dashboard.html

## Dashboard location

The generated dashboard is stored at:

    /workspaces/my-farm-advisor-runtime/data-pipeline/outputs/final-project/row_crop_dashboard.html

To serve the dashboard:

    python -m http.server 8000 --bind 0.0.0.0 \
      --directory /workspaces/my-farm-advisor-runtime/data-pipeline/outputs/final-project

Open the forwarded port 8000 and select
row_crop_dashboard.html.

The dashboard embeds its analytical data and Plotly
JavaScript. OpenStreetMap background tiles require
internet connectivity.

## Implementation

- run_dashboard.py: Workflow orchestration
- prepare_dashboard_data.py: Field discovery and integration
- generate_dashboard.py: Interactive dashboard generation
- generate_insights.py: Automated analytical interpretation

## Validation

The workflow was successfully executed using
assignment3-grower and a separate reproducibility
output directory.

The validation dataset contains one registered field,
230.3 acres, 1826 daily weather records, five seasonal
records and 13 interactive dashboard visualizations.

## Limitations

- USDA SSURGO polygon and point queries timed out.
  ISRIC SoilGrids was successfully integrated as an alternative.
- Missing soil measurements were not imputed.
- Heavy-rain exposure is an environmental sustainability
  proxy, not a direct measurement of soil health.
- NASA POWER weather data represents gridded estimates.
- NDVI is affected by crop type, observation timing,
  cloud coverage and seasonal development.
- Observed relationships do not establish causation.
- The workflow requires precomputed seasonal metrics.
- Multi-field operation is designed into the workflow
  but has not yet been validated using multiple real fields.

Raw datasets and generated dashboard outputs remain
in the runtime directory rather than the Git repository.

## Additional documentation

- DASHBOARD_INFO.md
- AI_USAGE.md
- SKILL.md


## SoilGrids integration

ISRIC SoilGrids provides modelled soil properties
at a native spatial resolution of 250 metres.

The demonstration field contains 18 raster layers,
covering six properties at three depth intervals:
0-5, 5-15 and 15-30 cm.

### Soil processing scripts

- `src/download_soilgrids.py`: Download soil rasters.
- `src/prepare_soilgrids_data.py`: Calculate field statistics.
- `src/prepare_grower_soil.py`: Process registered grower fields.
- `src/generate_soil_charts.py`: Generate soil visualizations.

Download soil data for a registered field using:

    python src/download_soilgrids.py --field-path "$FIELD"

FIELD must point to the registered runtime field directory.

The existing run_dashboard.py command automatically
processes available SoilGrids rasters.

### Additional outputs

- soilgrids_depth_profile.csv
- soilgrids_field_summary.csv
- Enhanced integrated_field_summary.csv

The demonstration dashboard contains:

- 1 registered field covering 230.3 acres.
- 5 growing seasons (2021-2025).
- 1,826 daily weather records.
- 18 soil depth profile records.
- 42 integrated attributes.
- 13 interactive visualizations.

SoilGrids estimates are static model predictions,
not annual measurements or laboratory results.


## Live dashboard

The Row Crop Intelligence Dashboard is publicly
accessible at:

https://farm-dashboard-gs.com

The dashboard is deployed using Cloudflare Workers
Static Assets and includes 13 interactive visualizations,
integrated agricultural datasets, SoilGrids analytics
and automated agricultural decision support.

The hosted dashboard is a standalone HTML snapshot.
Data updates require regenerating and redeploying
the dashboard.
