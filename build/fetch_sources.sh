#!/usr/bin/env bash
# Downloads the open data the map is built from into build/sources (about 135 MB).
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p sources cache
[ -d sources/osm ]      || git clone --depth 1 https://github.com/sankeer28/toronto-street-api sources/osm
[ -d sources/boundary ] || git clone --depth 1 https://github.com/adamw523/toronto-geojson sources/boundary
if [ ! -d sources/centreline ]; then
  git clone --depth 1 -b gh-pages --filter=blob:none --no-checkout https://github.com/skfd/toronto-streets-layer sources/centreline
  git -C sources/centreline sparse-checkout set --no-cone '/tiles/vector/14/'
  git -C sources/centreline checkout -q gh-pages
fi
