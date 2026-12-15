import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from task_manager import JsonTaskRepository, TaskService, TaskNotFoundError


class TaskIdentityTests(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.repo = JsonTaskRepository(Path(folder.name) / "tasks.json")
        self.service = TaskService(self.repo)

    def test_empty_list_keeps_next_id(self):
        first = self.service.create("Archive")
        self.service.delete(first.id)
        reopened = TaskService(self.repo)
        second = reopened.create("Review")
        self.assertGreater(second.id, first.id)
        with self.assertRaises(TaskNotFoundError):
            reopened.get(first.id)
        self.assertEqual(reopened.get(str(second.id)), second)
