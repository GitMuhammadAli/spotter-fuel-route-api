"""Builds data/us_places.csv from GeoNames. Only needed to refresh that file.

    curl -O https://download.geonames.org/export/dump/US.zip && unzip US.zip US.txt
    python tools/build_places.py US.txt fuel-prices-for-be-assessment.csv

Keeps every US place with a known population, plus each city in the price file.
When a state has two places with one name, the one with more people wins.
"""

import csv
import os
import sys
from pathlib import Path

import django

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
django.setup()

from fuel.places import STATE_CODES, place_key  # noqa: E402

TOWNSHIPS = {"ADM3", "ADM4"}
GONE = {"PPLH", "PPLQ", "PPLW"}  # historical, abandoned, destroyed

# Cities in the price file that GeoNames lists under another name, found by hand.
RENAMED = {
    ("Town of Corinth", "ME"): "Corinth",
    ("Township of Crescent", "PA"): "Crescent",
    ("Acoma Pueblo", "NM"): "Pueblo of Acoma",
}
# In GeoNames this one is a locality, not a town.
BY_HAND = [("Willow Beach", "AZ", 35.8703, -114.6594)]


def main(geonames: str, prices: str) -> None:
    with open(prices, newline="", encoding="utf-8-sig") as source:
        wanted = {(place_key(row["City"]), row["State"].strip()) for row in csv.DictReader(source)}
    best, by_other_name = {}, {}
    with open(geonames, encoding="utf-8") as source:
        for line in source:
            field = line.rstrip("\n").split("\t")
            name, others, kind, code, state = field[2], field[3], field[6], field[7], field[10]
            is_town = kind == "P" and code not in GONE
            if state not in STATE_CODES or not (is_town or (kind == "A" and code in TOWNSHIPS)):
                continue
            name = RENAMED.get((name, state), name)
            people = int(field[14])
            rank = is_town, people
            row = name, state, round(float(field[4]), 4), round(float(field[5]), 4)
            key = place_key(name), state
            if (people or key in wanted) and rank > best.get(key, ((False, -1),))[0]:
                best[key] = rank, row
            for other in others.split(","):
                key = place_key(other), state
                if key in wanted and rank > by_other_name.get(key, ((False, -1),))[0]:
                    by_other_name[key] = rank, (other, *row[1:])
    for key, value in by_other_name.items():
        best.setdefault(key, value)
    for row in BY_HAND:
        best.setdefault((place_key(row[0]), row[1]), (None, row))
    rows = sorted(row for _, row in best.values())
    with open(ROOT / "data" / "us_places.csv", "w", newline="", encoding="utf-8") as target:
        writer = csv.writer(target)
        writer.writerow(["name", "state", "lat", "lon"])
        writer.writerows(rows)
    missing = sum(state in STATE_CODES and (key, state) not in best for key, state in wanted)
    print(f"{len(rows)} places written, {missing} station cities still missing")


if __name__ == "__main__":
    main(*sys.argv[1:])
