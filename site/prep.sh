#!/bin/sh
# Prepare site/_data/ for `quarto preview` / `quarto render`. Run from anywhere.
# Copies the store byte-for-byte (no transformation), and computes the derived figures
# (cost_pct, and the labelled scenarios) with the canonical reference implementation --
# never with site code.
set -eu
HERE=$(cd "$(dirname "$0")" && pwd)
ROOT=$(cd "$HERE/.." && pwd)
# Interpreter: $PYTHON if set (CI sets it); else the project's .venv when present (the system
# python3 may be too old, e.g. 3.8 without zoneinfo); else python3.
if [ -n "${PYTHON:-}" ]; then
  PY=$PYTHON
elif [ -x "$ROOT/.venv/bin/python" ]; then
  PY="$ROOT/.venv/bin/python"
else
  PY=python3
fi
echo "prep.sh: using $("$PY" -c 'import sys; print(sys.executable, sys.version.split()[0])')"
OUT="$HERE/_data"
rm -rf "$OUT"
mkdir -p "$OUT/store"
cp "$ROOT"/store/observations/*.csv "$OUT/store/"
cp "$ROOT/schema/observation.schema.json" "$OUT/"
cp "$ROOT/docs/collection-outages.csv" "$OUT/"
cp "$ROOT/docs/DATA-DICTIONARY.csv" "$OUT/data-dictionary.csv"
(cd "$ROOT" && "$PY" -m normalise.reference.cost --out "$OUT/cost.csv")
(cd "$ROOT" && "$PY" -m normalise.reference.scenarios --out "$OUT/scenarios.csv")
# One combined download: every stored row with its cost joined, as CSV and Stata 14 .dta (Round 13)
"$PY" "$ROOT/site/build_combined.py" "$ROOT" "$OUT"
# manifest of store files (names only) and the commit this build was made from
"$PY" - "$OUT" "$ROOT" <<'PYEOF'
import json, subprocess, sys
from datetime import datetime, timezone
from pathlib import Path
out, root = Path(sys.argv[1]), Path(sys.argv[2])
files = sorted(p.name for p in (out / "store").glob("*.csv"))
# The collector's active connectors, read from collect/run.py's CONNECTORS literal without
# importing it (the site build needs no collector dependencies). A connector with rows in the
# store but not in this list is no longer collected automatically (e.g. BNZ, Tier 3 2026-12-13).
import ast
tree = ast.parse((root / "collect" / "run.py").read_text())
active = next(
    [k.value for k in node.value.keys]
    for node in tree.body
    if isinstance(node, ast.AnnAssign) and getattr(node.target, "id", None) == "CONNECTORS"
)
try:
    commit = subprocess.check_output(["git", "-C", str(root), "rev-parse", "HEAD"], text=True).strip()
except Exception:
    commit = None
(out / "manifest.json").write_text(json.dumps({
    "store_files": files,
    "active_connectors": active,
    "commit": commit,
    "built_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    # The Methodology page's summary is hand-written for one version; the page warns if this differs.
    "methodology_version": (lambda m: m.group(1) if m else None)(
        __import__("re").search(r"METHODOLOGY v(\d+\.\d+)", (root / "docs" / "METHODOLOGY.md").read_text().splitlines()[0])),
}, indent=1))
print(f"prep.sh: {len(files)} store files, {len(active)} active connectors, commit {commit}")
PYEOF

# Reader-facing provider table for Coverage, from PROVIDERS.md's fixed columns (Round 13)
"$PY" "$ROOT/site/build_providers.py" "$ROOT" "$OUT/providers.json"
