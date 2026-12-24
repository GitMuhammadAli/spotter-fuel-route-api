"""Where to buy fuel, and how much. The heart of the planner."""

from dataclasses import dataclass
from decimal import Decimal

from .models import Station

MAX_RANGE_MILES = 500
MILES_PER_GALLON = 10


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
    raise NotImplementedError("TODO: choose the fuel stops")
