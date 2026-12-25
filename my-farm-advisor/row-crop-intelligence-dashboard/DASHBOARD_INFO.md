# Supplementary Dashboard Information

## 1. Project overview

The Row Crop Intelligence Dashboard integrates
geospatial, environmental and vegetation information
to support agricultural monitoring and decision-making.

The demonstration uses the registered grower
assignment3-grower, Iowa Demo Farm and field
OSM_1428284928.

The field covers approximately 230.3 acres.

The analysis covers five growing seasons from
2021 to 2025.

## 2. Research and analytical questions

- How has observed vegetation performance changed?
- How does seasonal rainfall vary across years?
- Which seasons experienced prolonged dry periods?
- How does crop composition influence interpretation?
- How reliable are the available satellite observations?
- What environmental indicators warrant investigation?

## 3. Dataset description

| Dataset | Source | Purpose |
|---|---|---|
| Field boundaries | OpenStreetMap | Field location and acreage |
| Daily weather | NASA POWER | Environmental conditions |
| Vegetation metrics | Sentinel-2 | NDVI monitoring |
| Crop composition | USDA Cropland Data Layer | Dominant crop identification |
| Seasonal metrics | Assignment 3 | Integrated historical analysis |
| Soil attributes | ISRIC SoilGrids | Modelled soil characterization |

The SSURGO queries timed out. SoilGrids was successfully
integrated as an alternative soil data source.

## 4. Data preparation

The workflow discovers registered farms and fields,
loads their available runtime datasets and integrates
seasonal metrics using field identifiers.

Seasonal analysis uses March 1 to November 30.

The integrated dataset contains five field-season
records and 1826 daily weather records.

Field geometries are transformed to EPSG:4326
for geographical visualization.

Missing soil values are not fabricated or imputed.

## 5. Dashboard components

### KPI summary

Provides a grower-level overview of registered fields,
acreage, seasons, vegetation and environmental metrics.

### Geospatial field intelligence

Displays actual field boundaries on an OpenStreetMap
background.

Field colour represents latest available seasonal
observed peak NDVI on a continuous scale.

The colours are not validated crop-health risk classes.

### Vegetation analysis

Compares observed peak and mean NDVI across seasons.

### Rainfall and vegetation relationship

Explores associations between seasonal precipitation
and observed peak NDVI.

### Weather analysis

Visualizes monthly temperature and precipitation,
seasonal rainfall and environmental stress events.

### Sustainability analysis

Heavy-rain exposure is calculated as:

    Heavy-rain exposure (%) =
    100 * heavy-rain days / growing-season days

A heavy-rain day is defined as daily precipitation
greater than or equal to 25 mm.

This indicator describes exposure to potentially
erosive rainfall conditions. It does not directly
measure erosion or soil health.

### Data quality

Satellite observation usability and observation gaps
are presented to support appropriate interpretation.

### Decision support

Automated insights identify notable seasonal changes,
environmental exposure and data-quality limitations.

## 6. Analytical results

| Year | Rainfall mm | Peak NDVI | Mean NDVI | Longest dry spell days |
|---|---:|---:|---:|---:|
| 2021 | 886.1 | 0.903 | 0.451 | 20 |
| 2022 | 704.5 | 0.654 | 0.403 | 11 |
| 2023 | 561.1 | 0.650 | 0.350 | 22 |
| 2024 | 813.0 | 0.645 | 0.303 | 27 |
| 2025 | 780.3 | 0.619 | 0.296 | 18 |

### Finding 1: Vegetation performance

Mean observed NDVI declined from 0.451 in 2021
to 0.296 in 2025, approximately 34.4 percent.

This warrants investigation but does not independently
demonstrate declining crop health or yield.

### Finding 2: Seasonal rainfall

2023 recorded the lowest seasonal rainfall,
approximately 561.1 mm.

Its longest dry spell lasted 22 days.

### Finding 3: Rainfall distribution

2024 experienced the longest dry spell of 27 days
despite receiving approximately 813 mm of seasonal
rainfall.

Seasonal rainfall totals alone may conceal important
differences in rainfall distribution.

### Finding 4: Crop composition

Soybeans were the dominant classified crop from
2021 through 2024.

Corn was dominant in 2025, representing approximately
59.98 percent of classified field area.

Mixed crop composition and crop rotation should be
considered when comparing vegetation metrics.

### Finding 5: Satellite data quality

In 2025, all nine available NDVI observations passed
the Assignment 3 quality criteria.

However, the maximum observation gap was 45 days.
The observed peak may therefore differ from the
true seasonal peak.

### Finding 6: Sustainability exposure

2021 recorded ten heavy-rain days, representing
approximately 3.64 percent of the 275-day season.

This suggests a reason to investigate runoff and
erosion exposure, subject to soil, slope and
management information.

## 7. Agricultural decision support

Recommended follow-up actions include:

- Investigate the observed decline in NDVI using
  crop-specific growth stages and field observations.
- Review moisture availability during extended
  dry periods.
- Consider rainfall timing rather than relying
  solely on seasonal precipitation totals.
- Investigate drainage and erosion exposure
  where heavy rainfall occurs.
- Improve satellite observation coverage.
- Obtain verified soil attributes before making
  soil-specific management recommendations.

These are investigation priorities, not validated
agronomic prescriptions.

## 8. Limitations

- One real field is available for demonstration.
- Cross-field performance rankings cannot be
  established using this dataset.
- SSURGO acquisition was unsuccessful; SoilGrids was integrated.
- Satellite observation coverage varies by season.
- NASA POWER weather represents gridded estimates.
- Crop composition varies between seasons.
- NDVI does not directly measure crop yield.
- Observational relationships do not establish causation.
- No independent yield or soil-health ground truth
  is available.

## 9. Future enhancements

- Validate the workflow across multiple real fields.
- Compare SoilGrids estimates with verified SSURGO attributes.
- Add interactive field and season filters.
- Incorporate crop-specific phenological stages.
- Integrate soil moisture and yield observations.
- Develop validated field-risk indicators.

## 10. AI usage

AI assisted with workflow design, Python development,
visualization, analytical interpretation, debugging
and documentation.

See AI_USAGE.md for further information.


## SoilGrids analytical findings

Source: https://soilgrids.org/

Native spatial resolution: 250 metres.

Six soil properties were downloaded at three depth
intervals, producing 18 raster layers with 100%
valid field coverage.

### Methodology

Raster pixels are intersected with the field polygon.
Property means are weighted by intersection area.

The 0-30 cm summary uses depth thickness weights
of 5, 10 and 15 cm.

A minimum coverage threshold of 95% per layer
is required for combined depth-weighted estimates.

### Field-level soil characteristics

| Property | Estimated value (0-30 cm) |
|---|---:|
| Soil pH | 6.239 |
| Organic carbon | 16.69 g/kg |
| Bulk density | 1.547 g/cm3 |
| Sand | 8.081% |
| Silt | 52.700% |
| Clay | 39.218% |
| Texture total | 100.0% |
| Minimum field coverage | 100.0% |

Estimated soil texture: silty clay loam, close
to the silty clay classification boundary.

### Soil depth profile

| Depth | pH | Organic carbon (g/kg) | Bulk density (g/cm3) |
|---|---:|---:|---:|
| 0-5 cm | 6.380 | 27.884 | 1.361 |
| 5-15 cm | 6.301 | 17.600 | 1.557 |
| 15-30 cm | 6.150 | 12.352 | 1.602 |

### Agricultural interpretation

- High silt and clay content suggests potential
  water retention benefits and drainage concerns.
- Organic carbon concentration is approximately
  55.7% lower at 15-30 cm than at 0-5 cm.
- Bulk density increases with depth, warranting
  investigation of possible root restriction.
- Estimated soil pH is slightly acidic.
- The 27-day dry spell in 2024 highlights the
  importance of root-zone moisture assessment.
- Laboratory soil testing should precede amendment
  and drainage management decisions.

### Additional visualizations

10. Soil texture composition by depth.
11. Soil organic carbon by depth.
12. Soil pH by depth.
13. Soil bulk density by depth.

Four soil KPI cards, a field-level summary table
and automated soil insights are also included.

### Limitations

- SoilGrids values are modelled estimates.
- Complete raster coverage does not guarantee accuracy.
- Soil properties are static, not annual measurements.
- Depth-weighted pH is a descriptive average.
- Organic carbon concentration is not carbon stock.
- Soil characteristics cannot establish the causes
  of observed NDVI changes.
- Multi-field execution has not been independently
  validated beyond the demonstration field.
- Formal acceptance tests were not executed.
- Python syntax checks and the complete demonstration
  workflow were executed successfully.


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
