import unittest

from task_manager import ValidationError, validate_due_date, validate_task_id, validate_title


class ValidationEdgeTests(unittest.TestCase):
    def test_blank_title_is_rejected_after_whitespace_normalization(self):
        with self.assertRaises(ValidationError):
            validate_title("   ")

    def test_zero_and_negative_ids_are_rejected(self):
        for value in (0, -1, "0", "-2"):
            with self.assertRaises(ValidationError):
                validate_task_id(value)

    def test_empty_due_date_means_no_due_date(self):
        self.assertIsNone(validate_due_date(""))


if __name__ == "__main__":
    unittest.main()
