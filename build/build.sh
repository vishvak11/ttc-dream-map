#!/usr/bin/env bash
# Rebuilds the data files in docs/. Run fetch_sources.sh first.
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p cache
[ -f cache/raw.pkl ] || python3 1_load_streets.py
python3 2_place_stations.py
python3 3_route_lines.py
python3 4_export_map.py > /dev/null
[ "${1:-}" = "--skip-walking" ] || python3 5_walking_network.py
