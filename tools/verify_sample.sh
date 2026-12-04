#!/usr/bin/env bash
# Run in a clean Python environment from any working directory.
set -euo pipefail
root="$(cd "$(dirname "$0")/.." && pwd)"
pkg="inventory_analytics"
floor=98
out="$root/outputs/qa"
mkdir -p "$out"
cd "$root"
python -m pip install --no-deps --report "$out/install-report.json" -r requirements.txt -r "$root/requirements-qa.txt"
python -m pip check
python -m ruff check --config "$root/ruff.toml" "$pkg" tests
# Measure application code in the test parent and Python CLI subprocesses.
# Startup hook is enabled only in the verification commands below.
config="$out/coveragerc"
cat > "$config" <<EOF
[run]
branch = True
parallel = True
source = $pkg
data_file = $out/.coverage
EOF
rm -f "$out/.coverage" "$out"/.coverage.*
(
  export COVERAGE_PROCESS_START="$config"
  export PYTHONPATH="$root/tools/coverage_bootstrap${PYTHONPATH:+:$PYTHONPATH}"
  python -m unittest discover -s tests -v
  # The full steel protocol exercises the report and benchmark path separately.
  if [ "$pkg" = steel_inspection ]; then
    work="$root/outputs/benchmarks"
    mkdir -p "$work"
    python -m steel_inspection benchmark --protocol v1 --output "$work/v1" > "$out/v1.json"
    python tools/check_benchmark.py "$work/v1"
    python tools/check_reference.py "$work/v1" evidence/v1-summary.json
    python -m steel_inspection benchmark --protocol v2 --output "$work/v2" > "$out/v2.json"
    python tools/check_benchmark.py "$work/v2"
    python tools/check_reference.py "$work/v2" evidence/v2-summary.json
  fi
)
python -m coverage combine --rcfile="$config"
python -m coverage report --rcfile="$config" --show-missing --fail-under="$floor"
python -m coverage json --rcfile="$config" -o "$out/coverage.json"
python -m coverage xml --rcfile="$config" -o "$out/coverage.xml"
python -m pip freeze > "$out/installed.txt"
python -c 'import json,sys; from pathlib import Path; c=json.loads(Path(sys.argv[1]).read_text())["totals"]; print("PORTFOLIO_COVERAGE "+json.dumps({"statements":c["num_statements"],"covered_lines":c["covered_lines"],"branches":c["num_branches"],"covered_branches":c["covered_branches"],"combined_percent":c["percent_covered"]}))' "$out/coverage.json"
