import csv
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from fuel.cleaning import clean_rows

DEFAULT_FILE = settings.BASE_DIR / "fuel-prices-for-be-assessment.csv"


class Command(BaseCommand):
    help = "Load the fuel stations from the price file. Safe to run twice."

    def add_arguments(self, parser):
        parser.add_argument("file", nargs="?", type=Path, default=DEFAULT_FILE)

    def handle(self, *args, file, **options):
        if not file.is_file():
            raise CommandError(f"Price file not found: {file}")
        with file.open(newline="", encoding="utf-8-sig") as source:
            stations = clean_rows(csv.DictReader(source))
        # TODO: save them. Update or insert by opis_id, or delete all and insert again?
        self.stdout.write(f"{len(stations)} stations cleaned, nothing saved yet")
