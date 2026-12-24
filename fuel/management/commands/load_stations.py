import csv
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from fuel.cleaning import clean_rows
from fuel.models import Place, Station
from fuel.places import place_key

DEFAULT_FILE = settings.BASE_DIR / "fuel-prices-for-be-assessment.csv"


class Command(BaseCommand):
    help = "Load the fuel stations from the price file. Safe to run twice."

    def add_arguments(self, parser):
        parser.add_argument("file", nargs="?", type=Path, default=DEFAULT_FILE)

    def handle(self, *args, file, **options):
        if not file.is_file():
            raise CommandError(f"Price file not found: {file}")
        positions = {(p.key, p.state): p for p in Place.objects.all()}
        if not positions:
            raise CommandError("Run load_places first.")
        with file.open(newline="", encoding="utf-8-sig") as source:
            rows = clean_rows(csv.DictReader(source))

        stations, unplaced = [], []
        for row in rows:
            place = positions.get((place_key(row["city"]), row["state"]))
            if place is None:
                unplaced.append(f"{row['city']}, {row['state']}")
            else:
                stations.append(Station(**row, lat=place.lat, lon=place.lon))

        # All or nothing: a failed load leaves the old stations in place.
        with transaction.atomic():
            Station.objects.all().delete()
            Station.objects.bulk_create(stations, batch_size=1000)
        self.stdout.write(f"{len(stations)} of {len(rows)} stations loaded")
        if unplaced:
            self.stdout.write(f"Left out, city not found: {'; '.join(sorted(set(unplaced)))}")
