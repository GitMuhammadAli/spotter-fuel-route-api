"""Everything around choose_stops, without the network."""

import tempfile
from decimal import Decimal as D
from pathlib import Path
from unittest.mock import Mock, patch

import requests
from django.core.cache import cache
from django.core.management import CommandError, call_command
from django.test import SimpleTestCase, TestCase

from fuel import planner, routing
from fuel.corridor import nearest_station, stations_along
from fuel.models import Place, Station
from fuel.places import PlaceError, find_place, place_key
from fuel.stops import FuelStop, NoStationInRange


def station(opis_id, lat, lon, price="3.00"):
    return Station(
        pk=opis_id, opis_id=opis_id, name=f"Stop {opis_id}", address="Exit 1", city="Town",
        state="NE", price=D(price), lat=lat, lon=lon,
    )  # fmt: skip


def eastbound(miles=200):
    """A straight road along latitude 41 starting at longitude -100."""
    points = [(41.0, -100 + i * 0.01) for i in range(401)]
    return routing.measure(points, miles)


def osrm(code="Ok", meters=1609.344 * 200):
    """What OSRM answers for the road above."""
    line = [[-100 + i * 0.01, 41.0] for i in range(401)]
    body = {"code": code, "routes": [{"distance": meters, "geometry": {"coordinates": line}}]}
    return Mock(status_code=200, json=Mock(return_value=body))


class PlacesTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        for name, state in (("St. Louis", "MO"), ("McCalla", "AL"), ("New York City", "NY")):
            Place.objects.create(key=place_key(name), name=name, state=state, lat=1, lon=2)

    def test_spellings_that_should_match(self):
        for text in ("St. Louis, MO", "saint louis, missouri", "ST LOUIS , mo, USA"):
            with self.subTest(text=text):
                self.assertEqual(find_place(text).name, "St. Louis")
        self.assertEqual(find_place("Mc Calla, AL").name, "McCalla")
        self.assertEqual(find_place("New York, NY").name, "New York City")

    def test_clear_errors(self):
        for text, message in (
            ("Toronto, ON", "not in the USA"),
            ("Paris, France", "not in the USA"),
            ("Portland, OR", "No place called"),
            ("Chicago", "city and state"),
        ):
            with self.subTest(text=text), self.assertRaisesMessage(PlaceError, message):
                find_place(text)


class RoutingTest(SimpleTestCase):
    def setUp(self):
        cache.clear()

    def test_one_call_then_the_cache(self):
        with patch.object(routing.requests, "get", return_value=osrm()) as get:
            first = routing.get_route((41, -100), (41, -96))
            routing.get_route((41, -100), (41, -96))
        self.assertEqual(get.call_count, 1)
        self.assertAlmostEqual(first.length, 200)
        self.assertAlmostEqual(first.miles[200], 100)

    def test_failures_are_told_apart(self):
        with patch.object(routing.requests, "get", side_effect=requests.Timeout):
            with self.assertRaises(routing.RoutingError):
                routing.get_route((41, -100), (41, -96))
        with patch.object(routing.requests, "get", return_value=osrm("NoRoute")):
            with self.assertRaises(routing.NoRouteError):
                routing.get_route((41, -100), (21, -157))


class CorridorTest(SimpleTestCase):
    def test_only_stations_near_the_route_in_driving_order(self):
        stations = [
            station(1, 41.05, -97),  # 3.5 miles off, three quarters of the way
            station(2, 40.9, -99),  # 7 miles off, one quarter of the way
            station(3, 41.2, -98),  # 14 miles off
        ]
        found = stations_along(eastbound(), stations)
        self.assertEqual([s.opis_id for _, s in found], [2, 1])
        self.assertAlmostEqual(found[0][0], 50, delta=1)
        self.assertAlmostEqual(found[1][0], 150, delta=1)

    def test_nearest_station_prefers_the_cheaper_one_in_the_same_city(self):
        stations = [
            station(1, 41, -100, "3.50"),
            station(2, 41, -100, "3.10"),
            station(3, 42, -100),
        ]
        self.assertEqual(nearest_station((41.1, -100), stations).opis_id, 2)

    def test_start_far_from_every_station(self):
        with self.assertRaisesMessage(NoStationInRange, "nearest fuel station"):
            nearest_station((61.2, -149.9), [station(1, 48, -122)])


class TripApiTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        for name, lon in (("Start", -100), ("Finish", -96)):
            Place.objects.create(key=place_key(name), name=name, state="NE", lat=41, lon=lon)
        # Station 1 is 7 miles before the start, station 2 is halfway.
        Station.objects.bulk_create([station(1, 41, -100.13, "3.40"), station(2, 41, -98, "3.10")])

    def setUp(self):
        cache.clear()

    def get(self, choose=None, **query):
        choose = choose or (lambda miles, candidates: [])
        with (
            patch.object(planner, "choose_stops", side_effect=choose) as self.choose,
            patch.object(routing.requests, "get", return_value=osrm()) as self.osrm,
        ):
            return self.client.get(
                "/api/trip", {"start": "Start, NE", "finish": "Finish, NE"} | query
            )

    def test_the_truck_first_fuels_at_the_station_nearest_the_start(self):
        self.get()
        miles, candidates = self.choose.call_args.args
        self.assertEqual(miles, D("200.0"))
        self.assertEqual(
            [(c.mile, c.price) for c in candidates], [(0, D("3.40")), (100, D("3.10"))]
        )

    def test_answer(self):
        def choose(miles, candidates):
            return [
                FuelStop(candidates[0], D("10"), D("34.00")),
                FuelStop(candidates[1], D("10"), D("31.00")),
            ]

        response = self.get(choose)
        trip = response.json()
        self.assertEqual(response.status_code, 200)
        self.assertEqual((trip["total_gallons"], trip["total_cost"]), (20, 65))
        self.assertEqual([s["name"] for s in trip["stops"]], ["Stop 1", "Stop 2"])
        self.assertEqual(trip["route"]["coordinates"][0], [-100, 41])
        self.assertEqual(trip["route"]["coordinates"][-1], [-96, 41])
        self.assertEqual(self.osrm.call_count, 1)

    def test_errors_have_a_status_and_a_message(self):
        def gap(miles, candidates):
            raise NoStationInRange("No station for 510 miles after mile 20.")

        for response, status in (
            (self.get(start="Toronto, ON"), 400),
            (self.get(start="Nowhere, NE"), 400),
            (self.get(gap), 422),
        ):
            self.assertEqual(response.status_code, status)
            self.assertTrue(response.json()["detail"])
        self.assertEqual(self.client.get("/api/trip").status_code, 400)

    def test_routing_outage_is_a_502(self):
        with patch.object(routing.requests, "get", side_effect=requests.ConnectionError):
            response = self.client.get("/api/trip", {"start": "Start, NE", "finish": "Finish, NE"})
        self.assertEqual(response.status_code, 502)


class LoadStationsTest(TestCase):
    HEADER = "OPIS Truckstop ID,Truckstop Name,Address,City,State,Rack ID,Retail Price\n"

    def load(self, *rows):
        with tempfile.TemporaryDirectory() as folder:
            file = Path(folder) / "prices.csv"
            file.write_text(self.HEADER + "\n".join(rows))
            call_command("load_stations", file, stdout=Mock())

    def test_twice_gives_the_same_stations_and_a_new_file_replaces_them(self):
        Place.objects.create(key="TULSA", name="Tulsa", state="OK", lat=36.1, lon=-95.9)
        rows = ["1,A,I-44,Tulsa,OK,1,3.00", "2,B,I-44,Tulsa,OK,1,3.20"]
        self.load(*rows)
        self.load(*rows)
        self.assertEqual(Station.objects.count(), 2)
        self.load(rows[1])
        self.assertEqual([s.opis_id for s in Station.objects.all()], [2])

    def test_places_must_be_loaded_first(self):
        with self.assertRaisesMessage(CommandError, "load_places"):
            self.load("1,A,I-44,Tulsa,OK,1,3.00")
