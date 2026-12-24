"""Turns the raw price file into one row per US station."""

from collections.abc import Iterable
from decimal import Decimal

from .places import STATE_CODES

FOUR_PLACES = Decimal("0.0001")


def clean_rows(rows: Iterable[dict[str, str]]) -> list[dict]:
    """One dict per US station, keyed by its OPIS ID.

    The file has exact copies, stations under two names, and stations with several
    prices but no dates. Prices are kept in a set, so a copy or a second name never
    counts twice, and the station gets the average of its different prices.
    The first name in the file is kept.
    """
    stations: dict[int, dict] = {}
    prices: dict[int, set[Decimal]] = {}
    for raw in rows:
        row = {column: value.strip() for column, value in raw.items()}
        if row["State"] not in STATE_CODES:
            continue
        opis_id = int(row["OPIS Truckstop ID"])
        stations.setdefault(
            opis_id,
            {
                "opis_id": opis_id,
                "name": row["Truckstop Name"],
                "address": row["Address"],
                "city": row["City"],
                "state": row["State"],
            },
        )
        prices.setdefault(opis_id, set()).add(Decimal(row["Retail Price"]))
    return [
        station | {"price": (sum(p) / len(p)).quantize(FOUR_PLACES)}
        for station, p in zip(stations.values(), prices.values(), strict=True)
    ]
