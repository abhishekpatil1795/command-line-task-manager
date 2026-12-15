import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from task_manager import JsonTaskRepository, TaskService, ValidationError


class DeadlineEditsTests(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.repo = JsonTaskRepository(Path(folder.name) / "tasks.json")
        self.service = TaskService(self.repo)

    def test_clear_preserves_other_fields(self):
        task = self.service.create("Read", "high", "2028-02-29")
        self.service.update(task.id, clear_due_date=True)
        saved = TaskService(self.repo).get(task.id)
        self.assertIsNone(saved.due_date)
        self.assertEqual((saved.title, saved.priority), ("Read", "high"))

    def test_conflict_preserves_saved_deadline(self):
        task = self.service.create("Read", due_date="2028-02-29")
        with self.assertRaises(ValidationError):
            self.service.update(task.id, due_date="2028-03-01", clear_due_date=True)
        self.assertEqual(TaskService(self.repo).get(task.id).due_date, "2028-02-29")
