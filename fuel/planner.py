"""Puts a trip together: places, route, stations, stops and cost."""

from decimal import Decimal

from .corridor import nearest_station, stations_along
from .models import Station
from .places import find_place
from .routing import Route, get_route
from .stops import Candidate, FuelStop, choose_stops

LINE_SPACING_MILES = 0.25


def plan_trip(start_text: str, finish_text: str) -> dict:
    start, finish = find_place(start_text), find_place(finish_text)
    route = get_route((start.lat, start.lon), (finish.lat, finish.lon))
    trip_miles = one_decimal(route.length)
    stops = choose_stops(trip_miles, candidates_for(route, list(Station.objects.all())))
    return {
        "start": str(start),
        "finish": str(finish),
        "distance_miles": trip_miles,
        "total_gallons": sum((stop.gallons for stop in stops), Decimal(0)),
        "total_cost": sum((stop.cost for stop in stops), Decimal("0.00")),
        "stops": [describe(stop) for stop in stops],
        "route": {"type": "LineString", "coordinates": line(route)},
    }


def candidates_for(route: Route, stations: list[Station]) -> list[Candidate]:
    """Every station on the way, led by the one that fills the empty truck at the start."""
    first = nearest_station(route.points[0], stations)
    on_the_way = [
        Candidate(one_decimal(mile), station.price, station)
        for mile, station in stations_along(route, stations)
        if station.pk != first.pk
    ]
    return [Candidate(Decimal(0), first.price, first), *on_the_way]


def one_decimal(miles: float) -> Decimal:
    return Decimal(miles).quantize(Decimal("0.1"))


def describe(stop: FuelStop) -> dict:
    station = stop.candidate.station
    return {
        "mile": stop.candidate.mile,
        "name": station.name,
        "address": station.address,
        "city": station.city,
        "state": station.state,
        "lat": station.lat,
        "lon": station.lon,
        "price_per_gallon": stop.candidate.price,
        "gallons": stop.gallons,
        "cost": stop.cost,
    }


def line(route: Route) -> list[list[float]]:
    """The route for the map as [lon, lat], thinned out to keep the answer small."""
    kept, last = [], -LINE_SPACING_MILES
    for (lat, lon), mile in zip(route.points, route.miles, strict=True):
        if mile - last >= LINE_SPACING_MILES or mile == route.length:
            kept.append([round(lon, 5), round(lat, 5)])
            last = mile
    return kept
