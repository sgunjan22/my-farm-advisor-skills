# Field-Season Weather & NDVI Storylines

## 1. Overview

This skill generates annual agricultural field-season
dashboards by integrating daily weather observations,
USDA Cropland Data Layer (CDL) crop classifications,
and Sentinel-2 vegetation observations.

The solution provides automated weather analytics,
vegetation trend detection, event annotations,
data-quality validation, and multi-year comparisons.

## 2. Objectives

- Integrate weather, crop and satellite datasets.
- Identify significant seasonal weather events.
- Calculate growing degree days.
- Extract field-level NDVI statistics.
- Identify significant vegetation changes.
- Associate vegetation changes with weather conditions.
- Generate reproducible annual dashboards.

## 3. Study Area

Field ID: OSM_1428284928

Field slug: osm-1428284928

Grower: assignment3-grower

Farm: iowa-demo-farm

Location: Southern Iowa, United States

Approximate area: 230.32 acres

Analysis years: 2021-2025

Analysis window: March 1 to November 30

The field boundary was imported from an existing
repository example and ingested into the canonical
data-pipeline runtime structure following an
unsuccessful Overpass boundary retrieval attempt.

## 4. Data Sources

### NASA POWER

Daily weather data covering 2021-2025.

Variables used:

- T2M: Mean air temperature (degrees Celsius)
- T2M_MAX: Maximum air temperature
- T2M_MIN: Minimum air temperature
- PRECTOTCORR: Daily precipitation (mm)

The weather dataset contains 1,826 daily records
with no missing or duplicate dates in the
validated dataset.

### USDA Cropland Data Layer

Annual raster-based crop classifications are used
to determine the dominant crop and its percentage
within the field boundary.

The field contains mixed crop classifications
throughout the study period.

### Sentinel-2

Field-level NDVI statistics are extracted from
existing pipeline-generated NDVI rasters.

Only valid pixels within the selected field
boundary are included.

## 5. Analytical Methodology

### 5.1 Temporal Alignment

Daily weather records are retained on a complete
daily timeline.

Satellite observations are aligned using their
actual acquisition dates.

Missing NDVI observations are not replaced with
zero or treated as measured vegetation values.

### 5.2 NDVI

NDVI = (NIR - Red) / (NIR + Red)

Field-level statistics include:

- Mean NDVI
- Median NDVI
- Minimum and maximum NDVI
- Standard deviation
- Valid pixel count
- Valid pixel percentage
- Observation gap

An observation is usable when at least 70 percent
of field pixels are valid and NDVI values are
within the physical range of -1 to 1.

### 5.3 Growing Degree Days

Daily GDD is calculated using:

GDD = max(0, ((Tmax + Tmin) / 2) - Tbase)

The default base temperature is 10 degrees Celsius.

Cumulative GDD is the running sum of daily GDD
within the selected analysis window.

This is a simplified, uncapped thermal-time model
used consistently across the five years.

### 5.4 Weather Event Detection

Default analytical thresholds:

- Heavy precipitation: at least 25 mm/day
- Heat event: maximum temperature at least 35 C
- Cold conditions: minimum temperature below 5 C
- Potential frost: minimum temperature at or below 0 C
- Dry day: precipitation below 1 mm
- Dry spell: at least seven consecutive dry days

These thresholds are configurable analytical
assumptions, not universal crop damage thresholds.

### 5.5 Vegetation Event Detection

The event detection module identifies:

- Highest observed mean NDVI
- Significant increases in NDVI
- Significant decreases in NDVI
- Long observation gaps
- Rejected low-coverage observations

Observed peaks are not necessarily the actual
seasonal maximum because satellite observations
are temporally sparse.

### 5.6 Weather-NDVI Associations

Weather conditions are summarised between
significant consecutive usable NDVI observations.

Metrics include:

- Total precipitation
- Accumulated GDD
- Number of heat days
- Number of dry days

These associations describe temporal overlap.
They do not establish causal relationships.

## 6. Dashboard Design

Each annual dashboard contains four panels:

1. Field-average NDVI observations
2. Daily precipitation and dry spells
3. Temperature and extreme weather events
4. Cumulative growing degree days

All panels use a common seasonal date axis.

Automated annotations highlight representative
weather events, vegetation changes and
data-quality limitations.

## 7. Software Components

Source files are located in src/scripts/reporting/.

- storyline_data.py: Data loading and alignment
- storyline_metrics.py: Weather metrics and GDD
- storyline_events.py: Automated event detection
- storyline_associations.py: Weather-NDVI associations
- storyline_ndvi.py: NDVI raster extraction
- generate_field_storyline.py: Dashboard generation
- generate_season_summary.py: Multi-year summary

## 8. Data Quality Controls

- Required column validation
- Daily date completeness
- Duplicate date detection
- Missing weather value checks
- Non-negative precipitation
- Non-negative daily GDD
- Monotonic cumulative GDD
- NDVI range validation
- Minimum valid-pixel coverage
- Field-year crop classification
- Sparse satellite observation identification
- Dashboard image integrity

## 9. Limitations

- Satellite observations are sparse and irregular.
- Maximum usable observation gaps range from
  45 to 70 days across the five years.
- Mixed crop classifications limit crop-specific
  interpretation of field-average NDVI.
- The fixed March-November window is not based
  on verified planting and harvesting dates.
- Weather observations are gridded estimates,
  not measurements from an on-field weather station.
- GDD uses a simplified base-temperature model
  without crop-specific upper temperature caps.
- Weather-NDVI associations do not demonstrate
  causality or establish crop yield impacts.
- The upstream satellite pipeline reported a
  geographic CRS centroid warning.
- The imported example boundary is an alternative
  to the unsuccessful live boundary retrieval.

## 10. Generated Deliverables

Runtime output directory:

outputs/assignment-3/

Deliverables include:

- Five annual field-season dashboard PNG images
- Annual event CSV and JSON files
- Five-year NDVI quality summary
- Five-year seasonal analytical summary

All runtime data and generated outputs remain
outside the source repository.
