"""Where to buy fuel, and how much. The heart of the planner."""

from dataclasses import dataclass
from decimal import Decimal

from .models import Station

MAX_RANGE_MILES = 500
MILES_PER_GALLON = 10
CENT = Decimal("0.01")


class NoStationInRange(Exception):
    """A stretch of the trip is longer than one tank and has no station."""


@dataclass(frozen=True)
class Candidate:
    """A station the truck passes."""

    mile: Decimal  # distance from the start, one decimal
    price: Decimal  # dollars per gallon
    station: Station | None = None


@dataclass(frozen=True)
class FuelStop:
    candidate: Candidate
    gallons: Decimal
    cost: Decimal  # dollars, rounded to cents


def choose_stops(trip_miles: Decimal, candidates: list[Candidate]) -> list[FuelStop]:
    """The cheapest way to buy fuel for the whole trip.

    You can rely on:
      - `candidates` is sorted by mile
      - `candidates[0]` is at mile 0, where the truck starts with an empty tank
      - miles are Decimal, so 500 is exactly 500 and there is no float rounding

    Return only the stops where fuel is bought, in driving order. The truck should
    reach the finish with an empty tank, because leftover fuel is wasted money.

    Raise NoStationInRange if a gap between stations, or from the last station to
    the finish, is more than MAX_RANGE_MILES.
    """
    # The finish is one more place, with free fuel: the last leg needs no special case.
    finish = Candidate(mile=trip_miles, price=Decimal(0))
    places = [*candidates, finish]
    stops = []
    tank = Decimal(0)  # miles the truck can still drive
    here = 0
    while places[here] is not finish:
        station = places[here]
        in_range = [
            i
            for i in range(here + 1, len(places))
            if places[i].mile - station.mile <= MAX_RANGE_MILES
        ]
        if not in_range:
            gap = places[here + 1].mile - station.mile
            raise NoStationInRange(
                f"There is no fuel station for {gap} miles after mile {station.mile}."
            )

        cheaper = [i for i in in_range if places[i].price <= station.price]
        if cheaper:
            # Better fuel is ahead: buy just enough to get there.
            there = cheaper[0]
            needed = places[there].mile - station.mile
        else:
            # This is the best price for a full tank: fill up, then stop at the next best.
            there = min(in_range, key=lambda i: places[i].price)
            needed = Decimal(MAX_RANGE_MILES)

        if needed > tank:
            gallons = (needed - tank) / MILES_PER_GALLON
            stops.append(FuelStop(station, gallons, (gallons * station.price).quantize(CENT)))
            tank = needed
        tank -= places[there].mile - station.mile
        here = there
    return stops
