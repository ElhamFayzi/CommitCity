from datetime import date
import json
from pathlib import Path
import unittest

from commitcity.calendar import DateRange, Day, parse_calendar, synthetic_calendar
from commitcity.geometry import Projection, building_height, calendar_positions

FIXTURE = Path(__file__).parent / "fixtures" / "calendar.json"


class CalendarTests(unittest.TestCase):
    def test_parser_sorts_and_keeps_zero_days(self):
        days = parse_calendar(json.loads(FIXTURE.read_text()))
        self.assertEqual(days, [Day(date(2025, 1, 1), 4), Day(date(2025, 1, 5), 0)])

    def test_invalid_payloads(self):
        for broken in ({}, {"errors": [{"message": "arbitrary provider message"}]}, {"data": {"user": None}}):
            with self.subTest(broken=broken), self.assertRaises(ValueError):
                parse_calendar(broken)

    def test_bad_values_empty_and_duplicate_dates(self):
        for entries in ([], [{"date": "invalid", "contributionCount": 1}],
                        [{"date": "2025-01-01", "contributionCount": True}],
                        [{"date": "2025-01-01", "contributionCount": -1}],
                        [{"date": "2025-01-01", "contributionCount": 2}] * 2):
            fixture = json.loads(FIXTURE.read_text())
            fixture["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"][0]["contributionDays"] = entries
            with self.subTest(entries=entries), self.assertRaises(ValueError):
                parse_calendar(fixture)

    def test_date_range_is_inclusive_and_rejects_empty_selection(self):
        days = parse_calendar(json.loads(FIXTURE.read_text()))
        self.assertEqual(DateRange(days[0].date, days[0].date).filter(days), days[:1])
        with self.assertRaisesRegex(ValueError, "No calendar days"):
            DateRange(date(2025, 1, 2), date(2025, 1, 4)).filter(days)
        with self.assertRaises(ValueError):
            DateRange(days[1].date, days[0].date)

    def test_demo_is_reproducible_and_patterns_differ(self):
        steady = synthetic_calendar("steady")
        self.assertEqual(len(steady), 365)
        self.assertEqual(steady, synthetic_calendar("steady"))
        self.assertNotEqual(steady, synthetic_calendar("bursts"))

    def test_projection_and_depth_for_partial_weeks(self):
        projection = Projection()
        u, v = projection.project(2, 3, 20)
        self.assertEqual(u, -12)
        self.assertAlmostEqual(v, 23.8)
        self.assertEqual(len(projection.faces(0, 0, 0)), 1)
        self.assertEqual(len(projection.faces(0, 0, 1)), 3)
        days = parse_calendar(json.loads(FIXTURE.read_text()))
        self.assertEqual(calendar_positions(days), [(days[1], 1, 0), (days[0], 0, 3)])

    def test_height_scale_preserves_zero_and_peaks(self):
        self.assertEqual(building_height(0, 0, 8, 150, 0.65), 0)
        self.assertEqual(building_height(10, 10, 8, 150, 0.65), 150)
        self.assertLess(building_height(1, 10, 8, 150, 0.65),
                        building_height(5, 10, 8, 150, 0.65))
