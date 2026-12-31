# TTC dream map

An interactive map of a fan-made future rapid transit network for Toronto: 13 lines and 240 stations drawn on the real streets of the city, with a trip planner that combines trains and walking.

**This is a personal vision. It is not an official TTC map and is not affiliated with the TTC or Metrolinx.**

## What it does

- Zoom from the whole region to named streets
- Search for stations, streets, parks and corners such as "King & Dufferin"
- Focus on one line and see its full stop list
- Click anywhere to find the nearest station
- Plan a trip between two points, with up to four routes compared by time
- Solid lines are grade-separated; hollow lines are street-level LRT

## Run it on your computer

The page loads its data files, so it needs a small local server rather than opening the file directly:

```bash
python3 -m http.server 8000 -d docs
```

Then open http://localhost:8000.

## Put it online with GitHub Pages

In the repository, go to **Settings > Pages**, choose **Deploy from a branch**, then pick `main` and the `/docs` folder.

## What is in here

| Path | What it is |
|---|---|
| `docs/index.html` | The page: layout, map styling, search and trip panel |
| `docs/trip.js` | Trip engine: walking routes, train times, transfers, street-level sections |
| `docs/transit.json` | Lines and stations (generated) |
| `docs/streets.json`, `nature.json`, `walk.json` | Streets, parks and water, walking network (generated) |
| `build/stations.py` | Every station: its name and where it is |
| `build/3_route_lines.py` | The order of stops on each line and the streets it follows |
| `build/` | The scripts that turn open data into the files in `docs/` |

## Change the map

**Train speeds, waits and walking speed** are at the top of `docs/trip.js`. No rebuild is needed.

**Stations and lines** need a rebuild. You need Python 3 and git:

```bash
pip install -r build/requirements.txt
build/fetch_sources.sh              # once, about 135 MB
build/build.sh --skip-walking       # after each change
```

- To move or rename a station, edit `build/stations.py`. A place is either two crossing streets or a latitude and longitude. The optional third value is the name shown on the map.
- To change a line, edit the list `R` in `build/3_route_lines.py`. Each entry is a street or rail name to follow, then the stops along it. `D` means a straight link.
- Leave off `--skip-walking` to rebuild the walking network too.

`node build/test_trips.js` prints sample trips and run times as a check.

## Limits

- New station positions are estimates.
- Travel times are estimates from assumed speeds and waits, not a timetable.
- Buses, streetcars and the island ferry are not included.
- Some parks are missing from the source data.

## Data and credits

- Streets in Toronto: City of Toronto centreline, through [skfd/toronto-streets-layer](https://github.com/skfd/toronto-streets-layer). Contains information licensed under the [Open Government Licence - Toronto](https://open.toronto.ca/open-data-license/).
- Streets outside Toronto, parks, water and rail: © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), through [sankeer28/toronto-street-api](https://github.com/sankeer28/toronto-street-api). OpenStreetMap data is under the Open Database License (ODbL).
- City outline: [adamw523/toronto-geojson](https://github.com/adamw523/toronto-geojson).
- Map display: [MapLibre GL JS](https://maplibre.org/).

Keep these credits, and the credit line on the map, if you share or change this project.
