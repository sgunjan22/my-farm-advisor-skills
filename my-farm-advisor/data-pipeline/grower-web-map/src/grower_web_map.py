#!/usr/bin/env python3
"""Generate a lightweight interactive web map for a grower's farms and fields.

Reads the canonical runtime tree produced by the My Farm Advisor data pipeline:

    growers/<grower>/grower.json
    growers/<grower>/farms/<farm>/farm.json
    growers/<grower>/farms/<farm>/boundary/field_boundaries.geojson
    growers/<grower>/farms/<farm>/fields/<field>/field.json

Writes one HTML shell per grower: Leaflet loads from a CDN, Esri World Imagery
supplies the basemap, and the actual field polygons are embedded as compact
GeoJSON (coordinates rounded to ~0.1 m). No raster, imagery, or data bundle is
embedded, so a six-field grower stays in the tens of kilobytes.

Only the Python standard library is used.
"""

from __future__ import annotations

import argparse
import hashlib
import html
import json
import os
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

SUB_SKILL = "grower-web-map"
VERSION = "1.0.0"

IMAGERY_URL = (
    "https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery"
    "/MapServer/tile/{z}/{y}/{x}"
)
OSM_URL = "https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"

PALETTE = [
    "#1f77b4",
    "#d62728",
    "#2ca02c",
    "#ff7f0e",
    "#9467bd",
    "#17becf",
    "#8c564b",
    "#e377c2",
]

_OSM_ID = re.compile(r"^osm-(\d+)$", re.IGNORECASE)


# --------------------------------------------------------------------------
# small helpers
# --------------------------------------------------------------------------


def _warn(message: str) -> None:
    print(f"[{SUB_SKILL}] warning: {message}", file=sys.stderr)


def _fail(message: str) -> None:
    print(f"[{SUB_SKILL}] error: {message}", file=sys.stderr)
    raise SystemExit(2)


def _load_json(path: Path) -> dict[str, Any] | None:
    if not path.is_file():
        return None
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        _warn(f"could not read {path}: {exc}")
        return None
    return payload if isinstance(payload, dict) else None


def _resolve_data_root(raw: str | None) -> Path:
    value = raw or os.environ.get("DATA_PIPELINE_DATA_ROOT")
    if not value:
        _fail(
            "DATA_PIPELINE_DATA_ROOT is not set. Export it or pass --data-root."
        )
    root = Path(value).expanduser()
    if not root.is_absolute():
        _fail(f"data root must be absolute: {root}")
    if not root.is_dir():
        _fail(f"data root does not exist: {root}")
    root = root.resolve()

    # DATA_PIPELINE_DATA_ROOT is the outer runtime; the pipeline tree (and
    # therefore growers/) lives one level down. Accept either shape so the
    # script also works when pointed straight at the pipeline directory.
    if not (root / "growers").is_dir() and (root / "data-pipeline").is_dir():
        root = (root / "data-pipeline").resolve()
    return root


def _normalize_field_id(value: str) -> str:
    return value.strip().lower().replace("_", "-")


def _friendly_field_name(field_id: str, fallback: str | None) -> str:
    match = _OSM_ID.match(field_id)
    if match:
        return f"Field {match.group(1)}"
    return fallback or field_id


def _as_float(value: Any) -> float | None:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if number == number else None  # drop NaN


def _round_coords(value: Any) -> Any:
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, float)):
        return round(float(value), 6)
    if isinstance(value, (list, tuple)):
        return [_round_coords(item) for item in value]
    return value


def _visit_pairs(coords: Any, state: list[float]) -> None:
    if (
        isinstance(coords, (list, tuple))
        and len(coords) >= 2
        and isinstance(coords[0], (int, float))
        and isinstance(coords[1], (int, float))
    ):
        lon = float(coords[0])
        lat = float(coords[1])
        state[0] = min(state[0], lon)
        state[1] = min(state[1], lat)
        state[2] = max(state[2], lon)
        state[3] = max(state[3], lat)
        return
    if isinstance(coords, (list, tuple)):
        for item in coords:
            _visit_pairs(item, state)


def _geometry_bounds(geometry: dict[str, Any]) -> list[float] | None:
    coords = geometry.get("coordinates")
    if coords is None:
        return None
    state = [float("inf"), float("inf"), float("-inf"), float("-inf")]
    _visit_pairs(coords, state)
    if state[0] == float("inf"):
        return None
    return state


def _is_supported_geometry(geometry: dict[str, Any]) -> bool:
    return geometry.get("type") in {"Polygon", "MultiPolygon"} and bool(
        geometry.get("coordinates")
    )


def _field_lookup(farm_dir: Path) -> dict[str, dict[str, str]]:
    """Map normalized field id and slug to the canonical field metadata."""
    lookup: dict[str, dict[str, str]] = {}
    for metadata_path in sorted((farm_dir / "fields").glob("*/field.json")):
        payload = _load_json(metadata_path)
        if payload is None:
            continue
        slug = str(payload.get("field_slug") or metadata_path.parent.name)
        record = {
            "slug": slug,
            "display_name": str(payload.get("display_name") or slug),
            "field_id": str(payload.get("field_id") or ""),
        }
        for key in (
            _normalize_field_id(slug),
            _normalize_field_id(record["field_id"]),
        ):
            if key:
                lookup[key] = record
    return lookup


def _farm_name(
    farm_dir: Path, schedule_names: dict[str, str], farm_slug: str
) -> str:
    farm_meta = _load_json(farm_dir / "farm.json") or {}
    for candidate in (
        farm_meta.get("display_name"),
        schedule_names.get(farm_slug),
        farm_meta.get("farm_name"),
    ):
        if isinstance(candidate, str) and candidate.strip():
            return candidate.strip()
    return farm_slug.replace("-", " ").title()


def _grower_name(grower_dir: Path, grower_slug: str) -> str:
    payload = _load_json(grower_dir / "grower.json") or {}
    candidate = payload.get("display_name")
    if isinstance(candidate, str) and candidate.strip():
        return candidate.strip()
    return grower_slug


# --------------------------------------------------------------------------
# data assembly
# --------------------------------------------------------------------------


def _load_farm_features(
    *,
    farm_dir: Path,
    farm_slug: str,
    farm_name: str,
    grower_slug: str,
    grower_name: str,
    color: str,
) -> tuple[list[dict[str, Any]], list[str]]:
    lookup = _field_lookup(farm_dir)
    boundary_path = farm_dir / "boundary" / "field_boundaries.geojson"
    payload = _load_json(boundary_path)
    features: list[dict[str, Any]] = []
    used_inputs: list[str] = []

    raw_features: list[dict[str, Any]] = []
    if payload is not None:
        candidate = payload.get("features")
        if isinstance(candidate, list):
            raw_features = [item for item in candidate if isinstance(item, dict)]
        used_inputs.append(str(boundary_path))
    else:
        for per_field in sorted(
            (farm_dir / "fields").glob("*/boundary/field_boundary.geojson")
        ):
            per_payload = _load_json(per_field)
            if per_payload is None:
                continue
            candidate = per_payload.get("features")
            if isinstance(candidate, list):
                raw_features.extend(
                    item for item in candidate if isinstance(item, dict)
                )
            used_inputs.append(str(per_field))
        if raw_features:
            _warn(f"{farm_slug}: aggregate boundary missing, used per-field files")

    for feature in raw_features:
        geometry = feature.get("geometry")
        if not isinstance(geometry, dict) or not _is_supported_geometry(geometry):
            continue
        props = feature.get("properties")
        if not isinstance(props, dict):
            props = {}
        field_id = str(props.get("field_id") or "").strip()
        if not field_id:
            continue
        record = lookup.get(_normalize_field_id(field_id), {})
        field_slug = record.get("slug") or _normalize_field_id(field_id)
        field_name = _friendly_field_name(
            field_id, record.get("display_name") or field_slug
        )
        key = f"{farm_slug}/{field_slug}"
        rounded = {
            "type": geometry["type"],
            "coordinates": _round_coords(geometry["coordinates"]),
        }
        features.append(
            {
                "type": "Feature",
                "id": key,
                "geometry": rounded,
                "properties": {
                    "key": key,
                    "field_id": field_id,
                    "field_slug": field_slug,
                    "field_name": field_name,
                    "farm_slug": farm_slug,
                    "farm_name": farm_name,
                    "grower_slug": grower_slug,
                    "grower_name": grower_name,
                    "area_acres": _as_float(props.get("area_acres")),
                    "crop_name": str(props.get("crop_name") or "").strip(),
                    "county_name": str(props.get("county_name") or "").strip(),
                    "color": color,
                },
            }
        )
    return features, used_inputs


def _build_grower_payload(
    *,
    data_root: Path,
    grower_dir: Path,
    grower_slug: str,
    basemap: str,
) -> dict[str, Any]:
    grower_name = _grower_name(grower_dir, grower_slug)
    schedule = _load_json(grower_dir / "manifests" / "pipeline_schedule.json") or {}
    schedule_names = {
        str(entry.get("farm_slug")): str(entry.get("farm_name"))
        for entry in schedule.get("farms", [])
        if isinstance(entry, dict) and entry.get("farm_slug")
    }

    farm_dirs = sorted(
        path
        for path in (grower_dir / "farms").iterdir()
        if path.is_dir()
    )
    farms_payload: list[dict[str, Any]] = []
    features: list[dict[str, Any]] = []
    inputs: list[str] = [str(grower_dir / "grower.json")]
    skipped: list[dict[str, str]] = []

    for index, farm_dir in enumerate(farm_dirs):
        farm_slug = farm_dir.name
        farm_name = _farm_name(farm_dir, schedule_names, farm_slug)
        color = PALETTE[index % len(PALETTE)]
        farm_features, farm_inputs = _load_farm_features(
            farm_dir=farm_dir,
            farm_slug=farm_slug,
            farm_name=farm_name,
            grower_slug=grower_slug,
            grower_name=grower_name,
            color=color,
        )
        if not farm_features:
            skipped.append({"farm_slug": farm_slug, "reason": "no field polygons"})
            continue
        inputs.extend(farm_inputs)
        fields_payload = [
            {
                "key": item["properties"]["key"],
                "name": item["properties"]["field_name"],
                "acres": item["properties"]["area_acres"],
                "crop": item["properties"]["crop_name"],
            }
            for item in sorted(
                farm_features,
                key=lambda entry: (
                    entry["properties"]["field_name"],
                    entry["properties"]["field_id"],
                ),
            )
        ]
        acres = sum(
            item["properties"]["area_acres"] or 0.0 for item in farm_features
        )
        farms_payload.append(
            {
                "slug": farm_slug,
                "name": farm_name,
                "color": color,
                "field_count": len(farm_features),
                "acres": round(acres, 1),
                "fields": fields_payload,
            }
        )
        features.extend(farm_features)

    bounds_state = [float("inf"), float("inf"), float("-inf"), float("-inf")]
    for feature in features:
        feature_bounds = _geometry_bounds(feature["geometry"])
        if feature_bounds is None:
            continue
        bounds_state[0] = min(bounds_state[0], feature_bounds[0])
        bounds_state[1] = min(bounds_state[1], feature_bounds[1])
        bounds_state[2] = max(bounds_state[2], feature_bounds[2])
        bounds_state[3] = max(bounds_state[3], feature_bounds[3])
    bounds = (
        None
        if bounds_state[0] == float("inf")
        else [round(value, 6) for value in bounds_state]
    )

    unique_inputs: list[str] = []
    seen: set[str] = set()
    for item in inputs:
        path = Path(item)
        try:
            rel = str(path.relative_to(data_root))
        except ValueError:
            rel = str(path)
        if rel not in seen:
            seen.add(rel)
            unique_inputs.append(rel)

    return {
        "grower_slug": grower_slug,
        "grower_name": grower_name,
        "generated_at": datetime.now(timezone.utc)
        .isoformat(timespec="seconds")
        .replace("+00:00", "Z"),
        "version": VERSION,
        "basemap": basemap,
        "bounds": bounds,
        "farms": farms_payload,
        "geojson": {"type": "FeatureCollection", "features": features},
        "inputs_rel": unique_inputs,
        "skipped_farms": skipped,
    }


# --------------------------------------------------------------------------
# HTML
# --------------------------------------------------------------------------

_TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>__TITLE__</title>
<link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css" />
<style>
  :root {
    --ink: #1c2530;
    --muted: #5b6b7c;
    --line: #d8dee4;
    --panel: #ffffff;
    --accent: #1f6feb;
  }
  * { box-sizing: border-box; }
  html, body { margin: 0; padding: 0; height: 100%; }
  body {
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
    color: var(--ink);
    background: #0f1720;
  }
  #map { position: absolute; left: 340px; top: 0; right: 0; bottom: 0; }
  #sidebar {
    position: absolute; left: 0; top: 0; bottom: 0; width: 340px;
    display: flex; flex-direction: column;
    background: var(--panel); border-right: 1px solid var(--line);
    z-index: 1000;
  }
  #sidebar header { padding: 16px 16px 12px; border-bottom: 1px solid var(--line); }
  #sidebar h1 { margin: 0 0 2px; font-size: 18px; line-height: 1.25; }
  #sidebar .sub { margin: 0 0 10px; color: var(--muted); font-size: 12px; }
  #sidebar .stats { display: flex; gap: 14px; font-size: 12px; color: var(--muted); }
  #sidebar .stats strong { color: var(--ink); font-size: 14px; }
  #fit-all {
    margin-top: 12px; width: 100%; padding: 8px 10px; cursor: pointer;
    font: inherit; font-size: 13px; color: #fff; background: var(--accent);
    border: 0; border-radius: 6px;
  }
  #fit-all:hover { filter: brightness(1.08); }
  #field-list { flex: 1; overflow-y: auto; padding: 8px 12px 16px; }
  .farm-group { margin-top: 12px; }
  .farm-group h2 {
    display: flex; align-items: center; gap: 8px;
    margin: 0 0 2px; font-size: 13px; font-weight: 600;
  }
  .swatch {
    width: 10px; height: 10px; border-radius: 2px; flex: 0 0 auto;
    border: 1px solid rgba(0,0,0,.25);
  }
  .farm-meta { margin: 0 0 6px; color: var(--muted); font-size: 11px; }
  .field-row {
    display: flex; justify-content: space-between; align-items: baseline; gap: 8px;
    width: 100%; padding: 7px 8px; margin: 2px 0; cursor: pointer;
    font: inherit; font-size: 12px; text-align: left; color: var(--ink);
    background: transparent; border: 1px solid transparent; border-radius: 5px;
  }
  .field-row:hover { background: #f3f6f9; border-color: var(--line); }
  .field-row.active { background: #e8f0fe; border-color: #a8c7fa; }
  .field-name { font-weight: 500; }
  .field-acres { color: var(--muted); white-space: nowrap; }
  #sidebar footer {
    padding: 10px 16px; border-top: 1px solid var(--line);
    color: var(--muted); font-size: 10.5px; line-height: 1.4;
  }
  #sidebar footer a { color: var(--muted); }
  .field-popup { font-size: 12px; min-width: 190px; }
  .popup-title { font-size: 13px; font-weight: 600; margin-bottom: 6px; }
  .field-popup table { border-collapse: collapse; width: 100%; }
  .field-popup th, .field-popup td { padding: 2px 0; text-align: left; vertical-align: top; }
  .field-popup th { color: var(--muted); font-weight: 500; padding-right: 10px; white-space: nowrap; }
  .leaflet-popup-content { margin: 10px 12px; }
  @media (max-width: 760px) {
    #sidebar { width: 100%; top: auto; bottom: 0; height: 42vh; border-right: 0; border-top: 1px solid var(--line); }
    #map { left: 0; bottom: 42vh; }
    #sidebar header { padding: 10px 12px 8px; }
    #sidebar h1 { font-size: 15px; }
    #sidebar .stats { display: none; }
    #fit-all { margin-top: 8px; padding: 6px 8px; }
  }
</style>
</head>
<body>
<div id="map" role="application" aria-label="Grower field map"></div>
<aside id="sidebar">
  <header>
    <h1>__GROWER_NAME__</h1>
    <p class="sub">Grower field map &middot; __GENERATED_AT__</p>
    <div class="stats">
      <span><strong id="stat-farms">0</strong> farms</span>
      <span><strong id="stat-fields">0</strong> fields</span>
      <span><strong id="stat-acres">0</strong> ac</span>
    </div>
    <button id="fit-all" type="button">Fit all fields</button>
  </header>
  <div id="field-list"></div>
  <footer>
    Field boundaries from the My Farm Advisor data pipeline.
    Basemap imagery &copy; Esri, Maxar, Earthstar Geographics.
    Map generated by <code>__SUB_SKILL__</code> v__VERSION__.
  </footer>
</aside>
<script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>
<script>
(function () {
  "use strict";

  var DATA = __DATA__;
  var map = L.map("map", { preferCanvas: true, worldCopyJump: true });

  var imagery = L.tileLayer("__IMAGERY_URL__", {
    maxZoom: 19,
    maxNativeZoom: 19,
    attribution: "Imagery &copy; Esri, Maxar, Earthstar Geographics"
  });
  imagery.addTo(map);

  if (DATA.basemap === "both") {
    var streets = L.tileLayer("__OSM_URL__", {
      maxZoom: 19,
      attribution: "&copy; OpenStreetMap contributors"
    });
    L.control.layers(
      { "Esri World Imagery": imagery, "OpenStreetMap": streets },
      null,
      { position: "topright" }
    ).addTo(map);
  }
  L.control.scale({ imperial: true, metric: true, position: "bottomright" }).addTo(map);

  var layers = {};
  var rowByKey = {};
  var activeKey = null;

  function baseStyle(props) {
    return {
      color: props.color,
      weight: 2,
      opacity: 0.95,
      fillColor: props.color,
      fillOpacity: 0.18
    };
  }

  function highlightStyle(props) {
    return {
      color: "#ffffff",
      weight: 4,
      opacity: 1,
      fillColor: props.color,
      fillOpacity: 0.42
    };
  }

  function setActive(key) {
    activeKey = key;
    Object.keys(layers).forEach(function (layerKey) {
      var layer = layers[layerKey];
      layer.setStyle(
        layerKey === key
          ? highlightStyle(layer.feature.properties)
          : baseStyle(layer.feature.properties)
      );
    });
    Object.keys(rowByKey).forEach(function (rowKey) {
      rowByKey[rowKey].classList.toggle("active", rowKey === key);
    });
  }

  function popupNode(props) {
    var wrapper = document.createElement("div");
    wrapper.className = "field-popup";
    var title = document.createElement("div");
    title.className = "popup-title";
    title.textContent = props.field_name || props.field_id;
    wrapper.appendChild(title);

    var rows = [
      ["Grower", props.grower_name],
      ["Farm", props.farm_name],
      ["Field", props.field_name],
      ["Field ID", props.field_id],
      ["Area", props.area_acres == null ? "\u2014" : props.area_acres.toFixed(1) + " ac"],
      ["Crop", props.crop_name || "\u2014"],
      ["County", props.county_name || "\u2014"]
    ];
    var table = document.createElement("table");
    rows.forEach(function (pair) {
      var tr = document.createElement("tr");
      var th = document.createElement("th");
      th.textContent = pair[0];
      var td = document.createElement("td");
      td.textContent = pair[1];
      tr.appendChild(th);
      tr.appendChild(td);
      table.appendChild(tr);
    });
    wrapper.appendChild(table);
    return wrapper;
  }

  var fieldGroup = L.geoJSON(DATA.geojson, {
    style: function (feature) { return baseStyle(feature.properties); },
    onEachFeature: function (feature, layer) {
      var props = feature.properties;
      layers[props.key] = layer;
      layer.bindPopup(popupNode(props));
      layer.bindTooltip(props.field_name || props.field_id, {
        sticky: true,
        direction: "top"
      });
      layer.on("click", function () { setActive(props.key); });
    }
  }).addTo(map);

  var listEl = document.getElementById("field-list");
  var totalFields = 0;
  var totalAcres = 0;

  DATA.farms.forEach(function (farm) {
    totalFields += farm.field_count;
    totalAcres += farm.acres;

    var group = document.createElement("section");
    group.className = "farm-group";

    var heading = document.createElement("h2");
    var swatch = document.createElement("span");
    swatch.className = "swatch";
    swatch.style.background = farm.color;
    heading.appendChild(swatch);
    heading.appendChild(document.createTextNode(farm.name));
    group.appendChild(heading);

    var meta = document.createElement("p");
    meta.className = "farm-meta";
    meta.textContent = farm.field_count + " field" +
      (farm.field_count === 1 ? "" : "s") + " \u00b7 " + farm.acres.toFixed(1) + " ac";
    group.appendChild(meta);

    farm.fields.forEach(function (field) {
      var button = document.createElement("button");
      button.type = "button";
      button.className = "field-row";
      button.setAttribute("data-key", field.key);

      var name = document.createElement("span");
      name.className = "field-name";
      name.textContent = field.name;

      var acres = document.createElement("span");
      acres.className = "field-acres";
      acres.textContent = field.acres == null ? "" : field.acres.toFixed(1) + " ac";

      button.appendChild(name);
      button.appendChild(acres);
      button.addEventListener("click", function () { focusField(field.key); });
      rowByKey[field.key] = button;
      group.appendChild(button);
    });

    listEl.appendChild(group);
  });

  document.getElementById("stat-farms").textContent = String(DATA.farms.length);
  document.getElementById("stat-fields").textContent = String(totalFields);
  document.getElementById("stat-acres").textContent = totalAcres.toFixed(0);

  function fitAll() {
    var keys = Object.keys(layers);
    if (!keys.length) {
      map.setView([39.5, -98.35], 4);
      return;
    }
    var group = L.featureGroup(keys.map(function (key) { return layers[key]; }));
    map.fitBounds(group.getBounds(), { padding: [40, 40] });
  }

  function focusField(key) {
    var layer = layers[key];
    if (!layer) { return; }
    map.fitBounds(layer.getBounds(), { padding: [60, 60], maxZoom: 17 });
    layer.openPopup();
    setActive(key);
    var row = rowByKey[key];
    if (row && row.scrollIntoView) {
      row.scrollIntoView({ block: "nearest", behavior: "smooth" });
    }
  }

  document.getElementById("fit-all").addEventListener("click", function () {
    setActive(null);
    fitAll();
  });

  fitAll();
})();
</script>
</body>
</html>
"""


def _render_html(payload: dict[str, Any]) -> str:
    data_json = json.dumps(
        payload, separators=(",", ":"), ensure_ascii=True
    ).replace("</", "<\\/")
    document = _TEMPLATE
    replacements = {
        "__TITLE__": html.escape(
            f"{payload['grower_name']} - grower field map", quote=True
        ),
        "__GROWER_NAME__": html.escape(payload["grower_name"]),
        "__GENERATED_AT__": html.escape(payload["generated_at"]),
        "__SUB_SKILL__": SUB_SKILL,
        "__VERSION__": VERSION,
        "__IMAGERY_URL__": IMAGERY_URL,
        "__OSM_URL__": OSM_URL,
        "__DATA__": data_json,
    }
    for token, value in replacements.items():
        document = document.replace(token, value)
    return document


# --------------------------------------------------------------------------
# main
# --------------------------------------------------------------------------


def _grower_slugs(data_root: Path, requested: list[str], all_growers: bool) -> list[str]:
    growers_root = data_root / "growers"
    available = sorted(
        path.name
        for path in growers_root.iterdir()
        if path.is_dir() and (path / "farms").is_dir()
    )
    if all_growers or not requested:
        return available
    missing = [slug for slug in requested if slug not in available]
    for slug in missing:
        _warn(f"grower not found under {growers_root}: {slug}")
    return [slug for slug in requested if slug in available]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Generate a lightweight interactive Leaflet map for each grower "
            "in an installed My Farm Advisor data-pipeline runtime."
        )
    )
    parser.add_argument(
        "--grower-slug",
        action="append",
        default=[],
        help="Grower slug to map (repeatable). Defaults to every grower.",
    )
    parser.add_argument(
        "--all-growers",
        action="store_true",
        help="Map every grower under <data-root>/growers.",
    )
    parser.add_argument(
        "--data-root",
        default=None,
        help="Runtime data root (defaults to DATA_PIPELINE_DATA_ROOT).",
    )
    parser.add_argument(
        "--basemap",
        choices=["both", "esri"],
        default="both",
        help="'both' shows Esri imagery plus an OSM streets toggle; "
        "'esri' shows imagery only.",
    )
    args = parser.parse_args(argv)

    data_root = _resolve_data_root(args.data_root)
    slugs = _grower_slugs(data_root, args.grower_slug, args.all_growers)
    if not slugs:
        _fail(f"no growers with farms found under {data_root / 'growers'}")

    failures = 0
    for slug in slugs:
        grower_dir = data_root / "growers" / slug
        try:
            payload = _build_grower_payload(
                data_root=data_root,
                grower_dir=grower_dir,
                grower_slug=slug,
                basemap=args.basemap,
            )
        except Exception as exc:  # noqa: BLE001 - keep other growers running
            print(f"[{SUB_SKILL}] error: {slug}: {exc}", file=sys.stderr)
            failures += 1
            continue

        if not payload["geojson"]["features"]:
            _warn(f"{slug}: no field polygons found; skipping HTML")
            failures += 1
            continue

        document = _render_html(payload)
        encoded = document.encode("utf-8")
        reports_dir = grower_dir / "derived" / "reports"
        reports_dir.mkdir(parents=True, exist_ok=True)
        html_path = reports_dir / f"{slug}_map.html"
        html_path.write_bytes(encoded)

        manifest_dir = grower_dir / "manifests"
        manifest_dir.mkdir(parents=True, exist_ok=True)
        manifest_path = manifest_dir / "grower_web_map.json"
        html_rel = str(html_path.relative_to(data_root))
        manifest = {
            "subskill": SUB_SKILL,
            "version": VERSION,
            "grower_slug": slug,
            "generated_at": payload["generated_at"],
            "basemap": args.basemap,
            "farm_count": len(payload["farms"]),
            "field_count": len(payload["geojson"]["features"]),
            "html_rel": html_rel,
            "html_bytes": len(encoded),
            "html_sha256": hashlib.sha256(encoded).hexdigest(),
            "manifest_rel": str(manifest_path.relative_to(data_root)),
            "inputs_rel": payload["inputs_rel"],
            "skipped_farms": payload["skipped_farms"],
        }
        manifest_path.write_text(
            json.dumps(manifest, indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
        )
        print(
            f"[{SUB_SKILL}] {slug}: {manifest['farm_count']} farm(s), "
            f"{manifest['field_count']} field(s) -> {html_rel} "
            f"({len(encoded) / 1024:.1f} KB)"
        )

    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
