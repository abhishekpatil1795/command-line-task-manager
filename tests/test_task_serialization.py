import unittest

from task_manager import StorageError, Task, ValidationError


class TaskSerializationTests(unittest.TestCase):
    def test_complete_task_round_trip(self):
        task = Task(7, "Résumé review", "high", "2028-02-29")
        task.mark_complete()
        record = task.to_dict()
        self.assertEqual(Task.from_dict(record), task)
        record["title"] = "Changed"
        self.assertEqual(task.title, "Résumé review")

    def test_invalid_records(self):
        with self.assertRaises(StorageError):
            Task.from_dict({"id": 1})
        with self.assertRaises(ValidationError):
            Task.from_dict({"id": 1, "title": "Review", "completed": "false"})
