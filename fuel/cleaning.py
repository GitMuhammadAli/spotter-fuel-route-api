"""Turns the raw price file into one row per US station."""

from collections.abc import Iterable


def clean_rows(rows: Iterable[dict[str, str]]) -> list[dict]:
    """
    Takes the rows of the price file as csv.DictReader gives them (all text, spaces
    included). Returns one dict per station with these keys:

        opis_id (int), name, address, city, state (str), price (Decimal)
    """
    raise NotImplementedError("TODO: write the cleaning rule")
