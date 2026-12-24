import csv

from django.conf import settings
from django.core.management.base import BaseCommand
from django.db import transaction

from fuel.models import Place
from fuel.places import place_key

PLACES_FILE = settings.BASE_DIR / "data" / "us_places.csv"


class Command(BaseCommand):
    help = "Load US city coordinates. Safe to run twice."

    @transaction.atomic
    def handle(self, *args, **options):
        with PLACES_FILE.open(newline="", encoding="utf-8") as source:
            places = [Place(key=place_key(row["name"]), **row) for row in csv.DictReader(source)]
        Place.objects.all().delete()
        Place.objects.bulk_create(places, batch_size=2000)
        self.stdout.write(f"{len(places)} places loaded")
