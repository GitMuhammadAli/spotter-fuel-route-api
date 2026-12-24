"""Which stations are close to the route, and how far along it they are."""

from collections import defaultdict
from collections.abc import Iterable
from math import cos, radians

from .models import Station
from .routing import Point, Route, distance_miles
from .stops import NoStationInRange

# Stations sit at their city's position, so the highway exit can be some miles away.
MAX_MILES_FROM_ROUTE = 10
MAX_MILES_FROM_START = 100
CELL = 0.25  # degrees, wider than 10 miles everywhere in the 48 states
SAMPLE_MILES = 0.5


def stations_along(route: Route, stations: Iterable[Station]) -> list[tuple[float, Station]]:
    """(mile, station) for every station near the route, in driving order.

    The route is put into grid cells once. Each station is then compared with the few
    points in the cells around it, not with the whole route.
    """
    cells = defaultdict(list)
    last = -SAMPLE_MILES
    for (lat, lon), mile in zip(route.points, route.miles, strict=True):
        if mile - last >= SAMPLE_MILES or mile == route.length:
            cells[int(lat // CELL), int(lon // CELL)].append((lat, lon, mile))
            last = mile

    found = []
    for station in stations:
        row, column = int(station.lat // CELL), int(station.lon // CELL)
        shrink = cos(radians(station.lat))
        best = None
        for r in (row - 1, row, row + 1):
            for c in (column - 1, column, column + 1):
                for lat, lon, mile in cells.get((r, c), ()):
                    # Flat distance in degrees, squared: exact enough over 10 miles.
                    gap = (lat - station.lat) ** 2 + ((lon - station.lon) * shrink) ** 2
                    if best is None or gap < best[0]:
                        best = gap, mile
        if best and best[0] ** 0.5 * 69.1 <= MAX_MILES_FROM_ROUTE:
            found.append((best[1], station))
    return sorted(found, key=lambda item: item[0])


def nearest_station(point: Point, stations: Iterable[Station]) -> Station:
    """The closest station to a place. Equal distances go to the cheaper one."""
    station = min(stations, key=lambda s: (distance_miles(point, (s.lat, s.lon)), s.price))
    gap = distance_miles(point, (station.lat, station.lon))
    if gap > MAX_MILES_FROM_START:
        raise NoStationInRange(
            f"The nearest fuel station is {gap:.0f} miles from the start, so the truck cannot fuel."
        )
    return station
