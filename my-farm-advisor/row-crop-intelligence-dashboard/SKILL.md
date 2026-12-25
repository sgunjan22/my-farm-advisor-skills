# Row Crop Intelligence Dashboard Workflow

## Purpose

Generate an interactive agricultural intelligence
dashboard for a registered grower.

## When to use

Use this workflow when the user requests:

- Grower-level agricultural intelligence
- Historical crop performance analysis
- Field vegetation monitoring
- Weather and environmental stress analysis
- Sustainability indicators
- Integrated agricultural decision support

## Required inputs

1. Runtime directory
2. Registered grower ID
3. Precomputed field-season summary CSV
4. Output directory

## Workflow

1. Validate the runtime and grower.
2. Discover registered farms and fields.
3. Load field boundaries and weather data.
4. Process available SoilGrids rasters and integrate static soil characteristics with seasonal metrics.
5. Calculate sustainability and data-quality indicators.
6. Generate interactive visualizations.
7. Generate data-driven agricultural insights.
8. Save the dashboard and integrated datasets.

## Execution

Run:

    python src/run_dashboard.py \
      --runtime <runtime-directory> \
      --grower <grower-id> \
      --season-summary <season-summary.csv> \
      --output <output-directory>

## Data quality rules

- Preserve registered field identifiers.
- Use EPSG:4326 for web-map visualization.
- Do not fabricate missing soil or NDVI measurements.
- Preserve missing values and report data limitations.
- Report fields without seasonal metrics.
- Distinguish observed associations from causal findings.
- Treat sustainability indicators as analytical proxies.

## Output

Return the dashboard location, integrated data
locations, execution summary and known limitations.

This is a nested workflow within the my-farm-advisor
skill.


## SoilGrids processing

The reusable dashboard workflow automatically processes
available SoilGrids rasters for registered grower fields.

Use download_soilgrids.py to acquire missing raster layers.

Keep raw raster data in runtime field directories.

Distinguish modelled SoilGrids estimates from measured
soil properties and SSURGO attributes.

Do not interpret static soil characteristics as
annual soil trends or causal explanations of NDVI changes.
