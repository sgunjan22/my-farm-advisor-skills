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
records and nine dashboard visualizations.

## Limitations

- USDA SSURGO polygon and point queries timed out.
  Soil attributes were therefore unavailable.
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
