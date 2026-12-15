import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from task_manager import JsonTaskRepository, StorageError


class DamagedStorageTests(unittest.TestCase):
    def test_bad_documents_are_preserved(self):
        with TemporaryDirectory() as folder:
            path = Path(folder) / "tasks.json"
            repo = JsonTaskRepository(path)
            for raw in ('{"next_id":', '[]', '{"next_id": 1, "tasks": {}}',
                        '{"next_id": 2, "tasks": [{"id": 1}]}'):
                with self.subTest(raw=raw):
                    path.write_text(raw, encoding="utf-8")
                    with self.assertRaises(StorageError):
                        repo.load()
                    self.assertEqual(path.read_text(encoding="utf-8"), raw)
