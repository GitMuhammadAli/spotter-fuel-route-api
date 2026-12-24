"""The rules for choose_stops. Every expected total can be worked out by hand."""

from decimal import Decimal as D

from django.test import SimpleTestCase

from fuel.stops import Candidate, NoStationInRange, choose_stops


class ChooseStopsTest(SimpleTestCase):
    def plan(self, trip_miles, *stations):
        """`stations` are (mile, price). Returns [(mile, gallons, cost)]."""
        candidates = [Candidate(D(mile), D(price)) for mile, price in stations]
        stops = choose_stops(D(trip_miles), candidates)
        return [(stop.candidate.mile, stop.gallons, stop.cost) for stop in stops]

    def test_short_trip_buys_only_what_it_needs(self):
        self.assertEqual(self.plan("300", ("0", "3.00")), [(0, 30, D("90.00"))])

    def test_buys_just_enough_to_reach_a_cheaper_station(self):
        stops = self.plan("400", ("0", "4.00"), ("100", "3.00"))
        self.assertEqual(stops, [(0, 10, D("40.00")), (100, 30, D("90.00"))])

    def test_fills_up_before_a_dearer_station(self):
        stops = self.plan("700", ("0", "3.00"), ("400", "4.00"))
        self.assertEqual(stops, [(0, 50, D("150.00")), (400, 20, D("80.00"))])

    def test_dear_stations_are_passed_by(self):
        stops = self.plan("400", ("0", "3.00"), ("100", "5.00"), ("200", "3.50"))
        self.assertEqual(stops, [(0, 40, D("120.00"))])

    def test_long_trip_with_several_stops(self):
        stops = self.plan(
            "1200",
            ("0", "3.50"),
            ("300", "3.00"),
            ("700", "3.80"),
            ("750", "3.20"),
            ("1100", "3.10"),
        )
        self.assertEqual(
            stops,
            [
                (0, 30, D("105.00")),
                (300, 50, D("150.00")),
                (750, 30, D("96.00")),
                (1100, 10, D("31.00")),
            ],
        )

    def test_exactly_500_miles_is_allowed(self):
        self.assertEqual(self.plan("500", ("0", "3.00")), [(0, 50, D("150.00"))])
        stops = self.plan("1000", ("0", "3.00"), ("500", "3.10"))
        self.assertEqual(stops, [(0, 50, D("150.00")), (500, 50, D("155.00"))])

    def test_a_gap_over_500_miles_is_an_error(self):
        with self.assertRaises(NoStationInRange):
            self.plan("900", ("0", "3.00"), ("500.1", "3.00"))
        with self.assertRaises(NoStationInRange):
            self.plan("700", ("0", "3.00"), ("199.9", "3.00"))

    def test_two_stations_with_the_same_price(self):
        stops = self.plan("600", ("0", "3.00"), ("300", "3.00"))
        self.assertEqual(sum(gallons for _, gallons, _ in stops), 60)
        self.assertLessEqual(max(gallons for _, gallons, _ in stops), 50)  # one tank
        self.assertEqual(sum(cost for _, _, cost in stops), D("180.00"))

    def test_two_stations_at_the_same_mile(self):
        stops = self.plan("600", ("0", "4.00"), ("200", "3.50"), ("200", "3.00"))
        self.assertEqual(stops, [(0, 20, D("80.00")), (200, 40, D("120.00"))])

    def test_cost_is_rounded_to_cents(self):
        self.assertEqual(self.plan("101", ("0", "3.3373")), [(0, D("10.1"), D("33.71"))])
