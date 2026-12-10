#!/bin/sh
# Prepare site/_data/ for `quarto preview` / `quarto render`. Run from anywhere.
# Copies the store byte-for-byte (no transformation), and computes the only derived figure
# (cost_pct) with the canonical reference implementation -- never with site code.
set -eu
HERE=$(cd "$(dirname "$0")" && pwd)
ROOT=$(cd "$HERE/.." && pwd)
PY=${PYTHON:-python3}
OUT="$HERE/_data"
rm -rf "$OUT"
mkdir -p "$OUT/store"
cp "$ROOT"/store/observations/*.csv "$OUT/store/"
cp "$ROOT/schema/observation.schema.json" "$OUT/"
cp "$ROOT/docs/collection-outages.csv" "$OUT/"
(cd "$ROOT" && "$PY" -m normalise.reference.cost --out "$OUT/cost.csv")
# manifest of store files (names only) and the commit this build was made from
"$PY" - "$OUT" "$ROOT" <<'PYEOF'
import json, subprocess, sys
from datetime import datetime, timezone
from pathlib import Path
out, root = Path(sys.argv[1]), Path(sys.argv[2])
files = sorted(p.name for p in (out / "store").glob("*.csv"))
try:
    commit = subprocess.check_output(["git", "-C", str(root), "rev-parse", "HEAD"], text=True).strip()
except Exception:
    commit = None
(out / "manifest.json").write_text(json.dumps({
    "store_files": files,
    "commit": commit,
    "built_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
}, indent=1))
print(f"prep.sh: {len(files)} store files, commit {commit}")
PYEOF
