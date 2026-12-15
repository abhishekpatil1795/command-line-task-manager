import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory

from task_manager import run_cli


class CliActiveViewTests(unittest.TestCase):
    def test_filter_does_not_delete_completed_tasks(self):
        with TemporaryDirectory() as folder:
            args = ["--data-file", str(Path(folder) / "demo.json")]

            def invoke(*command):
                with redirect_stdout(StringIO()) as output:
                    self.assertEqual(run_cli(args + list(command)), 0)
                return output.getvalue()

            invoke("add", "Archive")
            invoke("add", "Review")
            invoke("complete", "1")
            active = invoke("list", "--active-only")
            self.assertIn("Review", active)
            self.assertNotIn("Archive", active)
            self.assertIn("Archive", invoke("list"))
