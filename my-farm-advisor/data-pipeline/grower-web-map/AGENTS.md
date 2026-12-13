# Local Instructions

## Purpose

This folder owns the grower-level interactive web map subskill: it reads an
installed runtime's grower tree and writes one lightweight Leaflet HTML map per
grower, plus a provenance manifest.

## Safe edit scope

Edits should stay in this folder and its children unless the user explicitly
asks for a broader skill change. Do not change the parent data-pipeline
`src/`, `scripts/install.sh`, or root policy from a subskill task unless
explicitly requested.

## Read nearby docs first

Read `GUIDE.md` first, then `../README.md` for the runtime contract and
`../AGENTS.md` for data-pipeline rules. The map reads paths defined in
`../src/scripts/lib/paths.py`; do not invent new runtime locations.

## Runtime contract

- The generator is standalone and stdlib-only; run it from the installed copy
  under `${DATA_PIPELINE_DATA_ROOT}/data-pipeline/skills/grower-web-map/`.
- Never write map output into the skill checkout. Runtime artifacts belong
  under `${DATA_PIPELINE_DATA_ROOT}/data-pipeline/growers/...`.
- The HTML embeds compact GeoJSON only. Do not embed rasters, imagery, or full
  data bundles, and keep provider attribution on the map.
- Provenance manifests record `*_rel` paths against the runtime root.

## Local validation

```bash
python3 -m py_compile my-farm-advisor/data-pipeline/grower-web-map/src/grower_web_map.py
```

Run `./scripts/validate.sh` from the repository root after structural changes,
and follow `examples/README.md` for an end-to-end runtime check.

## Local-delta-only reminder

This nested AGENTS.md only records instructions that differ from the parent or
root files. Do not duplicate root-wide asset, vendor, or validation policy here
except this pointer to `../../../AGENTS.md`.
