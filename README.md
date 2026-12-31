# TTC dream map

The transit map a true big city like Toronto deserves: 13 lines and 240 stations, drawn on the city's real streets, with a trip planner to try it out.

**[Open the live map](https://vishvak11.github.io/ttc-dream-map/)**

[![The full network, from Mississauga and Pearson Airport to Scarborough, and north to Richmond Hill](screenshot.png)](https://vishvak11.github.io/ttc-dream-map/)

*This is a fan project. It is not an official TTC map and is not affiliated with the TTC or Metrolinx.*

## The network

| Line | From | To | What it is |
|---|---|---|---|
| 1 | Major Mackenzie | Richmond Hill GO | Today's line, extended north on both branches |
| 2 | Sherway Gardens | Sheppard-McCowan | Today's line, extended at both ends |
| 3 | Downsview Park | Fairview | The Ontario Line, extended north at both ends |
| 4 | Jane Heights | Sheppard-Morningside | The Sheppard line, extended west and east |
| 5 | Mississauga City Centre / Square One | Kennedy | The Eglinton line, extended west, with a branch to Pearson Airport |
| 6 | Pearson Airport | Finch West | The Finch West LRT, extended to the airport |
| 7 | Kennedy | Sheppard-Morningside | An LRT through eastern Scarborough |
| 8 | Jane-Dundas | Main Street | A crosstown line along Dundas, College and Gerrard |
| 9 | Jane-Dundas | St Clair | An LRT along St Clair |
| 10 | Highway 407 | Windermere | A north-south line along Jane |
| 11 | Long Branch | Bingham | A waterfront LRT, with a branch to Union |
| 12 | Spadina | Union | An LRT down Spadina and along Queens Quay |
| UP Express | Pearson Airport | Union | The airport train, with more stops on the way |

On the map, a **solid line** is separated from traffic (in a tunnel, elevated or in its own corridor). A **hollow line** is street-level LRT.

## Explore the map

- **Find a place:** search for a station, street, park or corner, such as "King & Dufferin".
- **Follow a line:** pick one from the list to see all its stops.
- **Find the nearest station:** click anywhere on the map.
- **Plan a trip:** choose two points to compare routes by time, including the walk at each end.

## Run it on your computer

You need Python 3 and an internet connection.

```bash
git clone https://github.com/vishvak11/ttc-dream-map.git
cd ttc-dream-map
python3 -m http.server 8000 -d docs
```

Then open <http://localhost:8000>. Opening `docs/index.html` directly won't work, because the page has to load its data from a server.

## How trip times are estimated

| | Average wait | Top speed | Time lost per stop |
|---|---|---|---|
| Lines 1-5, 8 and 10 | 2 min | 54 km/h | 45 s |
| Lines 6, 7, 9, 11 and 12 | 3 min | 54 km/h | 45 s |
| UP Express | 7.5 min | 79 km/h | 70 s |

Street-level sections are capped at about 34 km/h. Walking is 5 km/h along real streets, plus 1 minute to get in or out of a station. A transfer adds the wait for the next train, but no time to walk between platforms.

**What's missing:** buses, streetcars, GO trains and the island ferry are not included. New station positions are estimates, and some parks are missing from the source data.

## Make your own version

### Change speeds and waits

Edit the `TRIP` settings at the top of `docs/trip.js` and reload the page. Speeds there are in metres per second.

### Change stations and lines

You need Python 3, git and Bash. Set up once (this downloads about 135 MB of map data):

```bash
pip install -r build/requirements.txt
bash build/fetch_sources.sh
```

**1. Place the station** in `build/stations.py`, using two crossing streets or a latitude and longitude:

```python
s('Shoreham', ('Jane Street', 'Shoreham Drive'))
s('Wilson', (43.7343, -79.4500))
```

To show a different name on the map, add it as a third value.

**2. Put it on a line** in the list `R` in `build/3_route_lines.py`. Each step gives the street or railway to follow, then the stops along it, in order. This is Line 12:

```python
('12', [('x', 'Spadina'),
        ('Spadina Avenue|Lower Spadina Avenue|Spadina Crescent',
         'Harbord,Knox,Kensington,Chinatown,Fashion District,Blue Jays Way,Queens Quay'),
        ('Queens Quay (West|East)', 'CN Tower,Harbourfront'),
        ('Bay Street', 'Union')]),
```

`'x'` marks the starting station, and `|` separates alternative street names. Use `D` instead of a street name to draw a straight link.

**3. Rebuild the map:**

```bash
bash build/build.sh --skip-walking
```

Leave off `--skip-walking` only if you also want to rebuild the walking network.

**4. Check it.** If you have Node.js, `node build/test_trips.js` prints sample trips and travel times.

## How it fits together

The scripts in `build/` turn open map data into the data files in `docs/`. The website is everything in `docs/`: static files, with no server code.

- `docs/index.html` is the page, including the map and search.
- `docs/trip.js` is the trip planner.
- `docs/*.json` are generated. Change the scripts in `build/`, not these files.

To host your own copy with GitHub Pages, go to **Settings > Pages** and deploy from the `main` branch and the `/docs` folder.

## Licence and credits

The code is under the [MIT License](LICENSE). The map data keeps the licences of its sources:

- **Toronto streets:** City of Toronto centreline, through [skfd/toronto-streets-layer](https://github.com/skfd/toronto-streets-layer). Contains information licensed under the [Open Government Licence - Toronto](https://open.toronto.ca/open-data-license/).
- **Streets outside Toronto, parks, water and rail:** © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), under the Open Database License (ODbL), through [sankeer28/toronto-street-api](https://github.com/sankeer28/toronto-street-api).
- **City outline:** [adamw523/toronto-geojson](https://github.com/adamw523/toronto-geojson).
- **Map display:** [MapLibre GL JS](https://maplibre.org/).

If you share or adapt this project, keep these credits and the credit line on the map.
