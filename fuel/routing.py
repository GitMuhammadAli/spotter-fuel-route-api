"""The driving route from OSRM. One call per trip, then cached."""

import logging
from dataclasses import dataclass
from itertools import accumulate, pairwise
from math import asin, cos, radians, sin, sqrt

import requests
from django.core.cache import cache

log = logging.getLogger(__name__)

OSRM_URL = "https://router.project-osrm.org/route/v1/driving"
TIMEOUT = (4, 12)  # seconds to connect, seconds to answer
CACHE_SECONDS = 24 * 3600
METERS_PER_MILE = 1609.344

Point = tuple[float, float]  # lat, lon


class RoutingError(Exception):
    """The routing service failed. The message is safe to show a user."""


class NoRouteError(Exception):
    """There is no road between the two places."""


@dataclass(frozen=True)
class Route:
    points: list[Point]
    miles: list[float]  # distance from the start at each point

    @property
    def length(self) -> float:
        return self.miles[-1]


def distance_miles(a: Point, b: Point) -> float:
    lat_a, lat_b = radians(a[0]), radians(b[0])
    h = sin((lat_b - lat_a) / 2) ** 2 + cos(lat_a) * cos(lat_b) * sin(radians(b[1] - a[1]) / 2) ** 2
    return 2 * 3958.8 * asin(sqrt(min(1, h)))


def get_route(start: Point, finish: Point) -> Route:
    key = f"route:{start[0]},{start[1]}:{finish[0]},{finish[1]}"
    route = cache.get(key)
    if route is None:
        route = fetch_route(start, finish)
        cache.set(key, route, CACHE_SECONDS)
    return route


def fetch_route(start: Point, finish: Point) -> Route:
    """The one network call. No retry, so a trip never costs more than one."""
    url = f"{OSRM_URL}/{start[1]},{start[0]};{finish[1]},{finish[0]}"
    try:
        response = requests.get(
            url,
            params={"overview": "full", "geometries": "geojson"},
            headers={"User-Agent": "fuel-stop-planner"},
            timeout=TIMEOUT,
        )
        data = response.json()
    except requests.RequestException as error:  # also covers a body that is not JSON
        log.warning("OSRM failed: %s", type(error).__name__)
        raise RoutingError("The routing service did not answer. Try again in a minute.") from error
    if data.get("code") in {"NoRoute", "NoSegment"}:
        raise NoRouteError("There is no road between these places.")
    if data.get("code") != "Ok":
        log.warning("OSRM answered %s %s", response.status_code, data.get("code"))
        raise RoutingError("The routing service could not plan this trip. Try again in a minute.")
    route = data["routes"][0]
    points = [(lat, lon) for lon, lat in route["geometry"]["coordinates"]]
    return measure(points, route["distance"] / METERS_PER_MILE)


def measure(points: list[Point], length: float) -> Route:
    """Distance from the start at every point, scaled to the length the service reports."""
    miles = list(accumulate((distance_miles(a, b) for a, b in pairwise(points)), initial=0.0))
    scale = length / miles[-1] if miles[-1] else 0.0
    return Route(points, [mile * scale for mile in miles])
