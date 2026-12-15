import unittest

from task_manager import ValidationError, validate_due_date


class TaskCalendarTests(unittest.TestCase):
    def test_leap_year_century_rule(self):
        self.assertEqual(validate_due_date("2000-02-29"), "2000-02-29")
        with self.assertRaises(ValidationError):
            validate_due_date("2100-02-29")

    def test_out_of_range_dates(self):
        for value in ("2026-04-31", "2026-13-01", "2026-01-00"):
            with self.subTest(value=value), self.assertRaises(ValidationError):
                validate_due_date(value)
