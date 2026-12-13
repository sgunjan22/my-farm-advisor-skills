# Grower Web Map Examples

No generated HTML is committed here: map output is runtime data and belongs
under `DATA_PIPELINE_DATA_ROOT`, outside the repo.

## Regenerate against seeded growers

```bash
export DATA_PIPELINE_DATA_ROOT="${DATA_PIPELINE_DATA_ROOT:-$HOME/my-farm-advisor-runtime}"

"$DATA_PIPELINE_DATA_ROOT/data-pipeline/.venv/bin/python" \
  "$DATA_PIPELINE_DATA_ROOT/data-pipeline/skills/grower-web-map/src/grower_web_map.py" \
  --all-growers
```

Expected output for two seeded growers with three fields each:

```text
[grower-web-map] ia-grower: 1 farm(s), 3 field(s) -> growers/ia-grower/derived/reports/ia-grower_map.html (NN.N KB)
[grower-web-map] il-grower: 1 farm(s), 3 field(s) -> growers/il-grower/derived/reports/il-grower_map.html (NN.N KB)
```

## Quick checks

```bash
html="$DATA_PIPELINE_DATA_ROOT/data-pipeline/growers/il-grower/derived/reports/il-grower_map.html"

# tile URL and field IDs present
grep -c "World_Imagery" "$html"
grep -o "osm-[0-9]*" "$html" | sort -u

# inline script parses
python3 - "$html" <<'PY'
import re, sys
text = open(sys.argv[1], encoding="utf-8").read()
script = re.findall(r"<script>(.*?)</script>", text, re.S)[-1]
open("/tmp/grower-web-map-check.js", "w", encoding="utf-8").write(script)
PY
node --check /tmp/grower-web-map-check.js
```

Serve it locally if the browser blocks `file://` popups:

```bash
python3 -m http.server 8000 \
  --directory "$DATA_PIPELINE_DATA_ROOT/data-pipeline/growers/il-grower/derived/reports"
```
