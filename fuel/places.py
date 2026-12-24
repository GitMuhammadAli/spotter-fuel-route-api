"""US place names. Finds coordinates in our own table, never on the network."""

import re

from .models import Place

US_STATES = {
    "Alabama": "AL", "Alaska": "AK", "Arizona": "AZ", "Arkansas": "AR", "California": "CA",
    "Colorado": "CO", "Connecticut": "CT", "Delaware": "DE", "District of Columbia": "DC",
    "Florida": "FL", "Georgia": "GA", "Hawaii": "HI", "Idaho": "ID", "Illinois": "IL",
    "Indiana": "IN", "Iowa": "IA", "Kansas": "KS", "Kentucky": "KY", "Louisiana": "LA",
    "Maine": "ME", "Maryland": "MD", "Massachusetts": "MA", "Michigan": "MI", "Minnesota": "MN",
    "Mississippi": "MS", "Missouri": "MO", "Montana": "MT", "Nebraska": "NE", "Nevada": "NV",
    "New Hampshire": "NH", "New Jersey": "NJ", "New Mexico": "NM", "New York": "NY",
    "North Carolina": "NC", "North Dakota": "ND", "Ohio": "OH", "Oklahoma": "OK", "Oregon": "OR",
    "Pennsylvania": "PA", "Rhode Island": "RI", "South Carolina": "SC", "South Dakota": "SD",
    "Tennessee": "TN", "Texas": "TX", "Utah": "UT", "Vermont": "VT", "Virginia": "VA",
    "Washington": "WA", "West Virginia": "WV", "Wisconsin": "WI", "Wyoming": "WY",
}  # fmt: skip
STATE_CODES = set(US_STATES.values())
CODE_BY_NAME = {name.upper(): code for name, code in US_STATES.items()}

ABBREVIATIONS = {
    "ST": "SAINT", "STE": "SAINTE", "FT": "FORT", "MT": "MOUNT",
    "N": "NORTH", "S": "SOUTH", "E": "EAST", "W": "WEST",
}  # fmt: skip


class PlaceError(ValueError):
    """The text is not a US place we know. The message is safe to show a user."""


def place_key(city: str) -> str:
    """One spelling per city: "St. Louis" and "SAINT LOUIS", "Mc Calla" and "McCalla"."""
    words = re.sub(r"[^A-Z0-9]+", " ", city.upper().replace("'", "").replace(".", "")).split()
    return "".join(ABBREVIATIONS.get(word, word) for word in words)


def find_place(text: str) -> Place:
    """The place for "Chicago, IL" or "Chicago, Illinois, USA"."""
    parts = [part.strip() for part in text.split(",") if part.strip()]
    if len(parts) > 2 and parts[-1].upper() in {"US", "USA", "UNITED STATES"}:
        parts.pop()
    if len(parts) != 2:
        raise PlaceError(f'Write "{text}" as city and state, for example "Chicago, IL".')
    city, state = parts[0], parts[1].upper()
    code = CODE_BY_NAME.get(state, state)
    if code not in STATE_CODES:
        raise PlaceError(f'"{text}" is not in the USA. Only US states are supported.')
    key = place_key(city)
    places = Place.objects.filter(state=code)
    # The data says "New York City", most people write "New York".
    place = places.filter(key=key).first() or places.filter(key=f"{key}CITY").first()
    if place is None:
        raise PlaceError(f'No place called "{city}" was found in {code}.')
    return place
