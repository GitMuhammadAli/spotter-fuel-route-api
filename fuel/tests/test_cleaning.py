import csv
from decimal import Decimal
from unittest import skipUnless

from django.test import SimpleTestCase

from fuel.cleaning import clean_rows
from fuel.management.commands.load_stations import DEFAULT_FILE


def row(**changes):
    return {
        "OPIS Truckstop ID": "1",
        "Truckstop Name": "Stop",
        "Address": "I-44",
        "City": "Tulsa",
        "State": "OK",
        "Rack ID": "1",
        "Retail Price": "3.00",
    } | changes


class CleanRowsTest(SimpleTestCase):
    def test_canada_is_left_out(self):
        rows = [row(), row(**{"OPIS Truckstop ID": "2", "State": "ON"})]
        self.assertEqual([s["opis_id"] for s in clean_rows(rows)], [1])

    def test_spaces_are_removed(self):
        self.assertEqual(clean_rows([row(City="Tulsa   ")])[0]["city"], "Tulsa")

    def test_copies_and_second_names_do_not_change_the_average(self):
        rows = [
            row(),
            row(City="Tulsa  "),
            row(**{"Truckstop Name": "Other name"}),
            row(**{"Retail Price": "4.00"}),
        ]
        stations = clean_rows(rows)
        self.assertEqual(len(stations), 1)
        self.assertEqual((stations[0]["name"], stations[0]["price"]), ("Stop", Decimal("3.5")))


@skipUnless(DEFAULT_FILE.is_file(), "the price file is not in this folder")
class RealFileTest(SimpleTestCase):
    def test_station_count_and_a_known_average(self):
        with DEFAULT_FILE.open(newline="", encoding="utf-8-sig") as source:
            stations = {s["opis_id"]: s for s in clean_rows(csv.DictReader(source))}
        self.assertEqual(len(stations), 6626)
        self.assertEqual(stations[105]["price"], Decimal("3.3373"))
