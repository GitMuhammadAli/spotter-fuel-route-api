# Fuel stop planner API

Give it a start and a finish in the USA. It returns the route, the cheapest places to buy fuel and
the total fuel cost, for a truck that drives 500 miles on a tank and 10 miles on a gallon.

> **Status:** `choose_stops` in `fuel/stops.py` is still being written. Until then its tests fail and
> a valid trip gives an error.

## Run it

You need Python 3.12 or newer. No API keys.

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
```

Put `fuel-prices-for-be-assessment.csv`, as supplied with the assessment, next to `manage.py`. It is
not in the repo because it is not ours to publish. Then:

```bash
python manage.py load_places      # 40,881 US places, from data/us_places.csv
python manage.py load_stations    # 6,626 stations
python manage.py runserver
```

- **API:** `http://127.0.0.1:8000/api/trip?start=Chicago, IL&finish=Denver, CO`
- **Map of the same trip:** http://127.0.0.1:8000/map
- **Postman:** import `postman/fuel-stop-planner.postman_collection.json`
- **Tests:** `python manage.py test` (they never use the network)

## The answer

| Field | Meaning |
|---|---|
| `distance_miles`, `total_gallons`, `total_cost` | the whole trip, in miles, gallons and US dollars |
| `stops` | in driving order: `mile`, station name, address, position, `price_per_gallon`, `gallons`, `cost` |
| `route` | GeoJSON line, ready for any map |

Errors come as `{"detail": "..."}`:

| Status | When |
|---|---|
| 400 | a place is outside the USA, unknown, or not written as "City, ST" |
| 422 | there is no road, or no station within range |
| 502 | the routing service is down |

## How it works

1. **Places** (`places.py`): both cities are found in our own table, so there is no geocoding call.
2. **Route** (`routing.py`): one call to the free OSRM server, with a timeout. The route is cached for a day.
3. **Stations on the way** (`corridor.py`): the route is put on a grid, so each station is compared
   only with the road close to it.
4. **Stops** (`stops.py`): plain Python with no database or network, using `Decimal` for miles and money.

## Speed

Measured on a laptop with 6 real trips of 195 to 3,324 miles:

| | Time | Routing calls |
|---|---|---|
| First request | 0.8 to 1.6 s, mostly waiting for OSRM | 1 |
| Same trip again | 0.1 to 0.3 s | 0 |

## Assumptions

- **The truck starts empty.** It buys its first fuel at the start, at the price of the station nearest
  the start city. If that station is over 100 miles away, the answer is an error.
- **The truck arrives empty.** It buys only the fuel this trip needs.
- **Price of a station:** the file lists some stations several times with different prices and no
  dates. Each different price counts once, and the station gets their average.
- **USA only:** the 620 Canadian rows are left out.
- **Station position:** the file has no coordinates, so a station sits at the centre of its city. A
  station within 10 miles of the route counts as on the way, and the detour to it is not added.

## Limits and next steps

- **Lowest cost can mean many small stops.** A stop has no cost of its own yet. A fixed cost or a
  minimum purchase per stop would give fewer, larger ones.
- **Exact station positions** from their addresses would allow a narrower corridor and real detours.
- **Car roads:** the public OSRM server has no truck profile, and it is a demo server. Production
  needs its own routing server.
- **The cache is in memory,** so it is per process and empties on restart.

## Data and tools

Place names and coordinates come from [GeoNames](https://www.geonames.org/) (CC BY 4.0), trimmed by
`tools/build_places.py`. Routes come from [OSRM](https://project-osrm.org/) with OpenStreetMap data.
