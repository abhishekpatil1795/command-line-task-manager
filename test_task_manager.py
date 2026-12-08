import json
import tempfile
import unittest
from pathlib import Path

from task_manager import (
    JsonTaskRepository,
    StorageError,
    TaskNotFoundError,
    TaskService,
    ValidationError,
)


class TaskServiceTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.path = Path(self.temp_dir.name) / "tasks.json"
        self.service = TaskService(JsonTaskRepository(self.path))

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_crud_and_persistence(self):
        task = self.service.create("Write tests", "high", "2026-12-31")
        self.assertEqual(task.id, 1)
        self.service.update(1, title="Write thorough tests", priority="low")
        self.assertEqual(self.service.get(1).title, "Write thorough tests")
        self.service.complete(1)
        self.assertTrue(self.service.get(1).completed)
        self.service.delete(1)
        with self.assertRaises(TaskNotFoundError):
            self.service.get(1)
        reloaded = TaskService(JsonTaskRepository(self.path))
        self.assertEqual(reloaded.list(), [])
        self.assertEqual(reloaded.create("Second task").id, 2)

    def test_validation(self):
        with self.assertRaises(ValidationError):
            self.service.create(" ")
        with self.assertRaises(ValidationError):
            self.service.create("Task", "urgent")
        with self.assertRaises(ValidationError):
            self.service.create("Task", due_date="tomorrow")
        with self.assertRaises(TaskNotFoundError):
            self.service.update(99, title="missing")

    def test_clear_due_date(self):
        self.service.create("Task", due_date="2026-01-01")
        self.service.update(1, clear_due_date=True)
        self.assertIsNone(self.service.get(1).due_date)

    def test_corrupt_json_is_reported(self):
        self.path.write_text("not json", encoding="utf-8")
        with self.assertRaises(StorageError):
            TaskService(JsonTaskRepository(self.path))


class CliTests(unittest.TestCase):
    def test_cli_commands(self):
        from io import StringIO
        from contextlib import redirect_stdout
        from task_manager import run_cli

        with tempfile.TemporaryDirectory() as directory:
            path = str(Path(directory) / "tasks.json")
            output = StringIO()
            with redirect_stdout(output):
                self.assertEqual(run_cli(["--data-file", path, "add", "Read docs", "--due", "2026-12-10"]), 0)
                self.assertEqual(run_cli(["--data-file", path, "list"]), 0)
            self.assertIn("Read docs", output.getvalue())


if __name__ == "__main__":
    unittest.main()

