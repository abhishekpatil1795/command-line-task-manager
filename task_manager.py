"""Object-oriented command-line task manager with JSON persistence."""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict, dataclass
from datetime import date
from pathlib import Path
from typing import Any


class TaskManagerError(Exception):
    """Base class for expected task-manager errors."""


class ValidationError(TaskManagerError):
    """Raised when user input is invalid."""


class TaskNotFoundError(TaskManagerError):
    """Raised when a task ID does not exist."""


class StorageError(TaskManagerError):
    """Raised when task data cannot be read or written."""


VALID_PRIORITIES = ("low", "medium", "high")


def validate_title(title: str) -> str:
    if not isinstance(title, str) or not title.strip():
        raise ValidationError("title must not be empty")
    return title.strip()


def validate_priority(priority: str) -> str:
    normalized = priority.lower().strip() if isinstance(priority, str) else ""
    if normalized not in VALID_PRIORITIES:
        raise ValidationError("priority must be one of: low, medium, high")
    return normalized


def validate_due_date(due_date: str | None) -> str | None:
    if due_date in (None, ""):
        return None
    try:
        date.fromisoformat(due_date)
    except (TypeError, ValueError) as exc:
        raise ValidationError("due date must use YYYY-MM-DD format") from exc
    return due_date


def validate_task_id(task_id: int | str) -> int:
    try:
        parsed = int(task_id)
    except (TypeError, ValueError) as exc:
        raise ValidationError("task ID must be a positive integer") from exc
    if parsed < 1:
        raise ValidationError("task ID must be a positive integer")
    return parsed


@dataclass
class Task:
    id: int
    title: str
    priority: str = "medium"
    due_date: str | None = None
    completed: bool = False

    def __post_init__(self) -> None:
        self.id = validate_task_id(self.id)
        self.title = validate_title(self.title)
        self.priority = validate_priority(self.priority)
        self.due_date = validate_due_date(self.due_date)
        if not isinstance(self.completed, bool):
            raise ValidationError("completed must be a boolean")

    def mark_complete(self) -> None:
        self.completed = True

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Task":
        try:
            return cls(**data)
        except TypeError as exc:
            raise StorageError("task data has an invalid shape") from exc


class JsonTaskRepository:
    """Persists tasks in a versioned JSON document."""

    def __init__(self, path: str | Path = "tasks.json") -> None:
        self.path = Path(path)

    def load(self) -> tuple[int, list[Task]]:
        if not self.path.exists():
            return 1, []
        try:
            with self.path.open("r", encoding="utf-8") as file:
                payload = json.load(file)
            if not isinstance(payload, dict) or not isinstance(payload.get("next_id"), int):
                raise StorageError("task file has an invalid format")
            raw_tasks = payload.get("tasks", [])
            if not isinstance(raw_tasks, list):
                raise StorageError("task file has an invalid task list")
            tasks = [Task.from_dict(item) for item in raw_tasks]
            return payload["next_id"], tasks
        except StorageError:
            raise
        except (OSError, json.JSONDecodeError) as exc:
            raise StorageError(f"could not read {self.path}: {exc}") from exc

    def save(self, next_id: int, tasks: list[Task]) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        payload = {"version": 1, "next_id": next_id, "tasks": [task.to_dict() for task in tasks]}
        temporary = self.path.with_suffix(self.path.suffix + ".tmp")
        try:
            with temporary.open("w", encoding="utf-8") as file:
                json.dump(payload, file, indent=2)
                file.write("\n")
            temporary.replace(self.path)
        except OSError as exc:
            raise StorageError(f"could not write {self.path}: {exc}") from exc


class TaskService:
    """Application operations over the task repository."""

    def __init__(self, repository: JsonTaskRepository) -> None:
        self.repository = repository
        self.next_id, self.tasks = repository.load()

    def _save(self) -> None:
        self.repository.save(self.next_id, self.tasks)

    def create(self, title: str, priority: str = "medium", due_date: str | None = None) -> Task:
        task = Task(self.next_id, title, priority, due_date)
        self.tasks.append(task)
        self.next_id += 1
        self._save()
        return task

    def list(self, include_completed: bool = True) -> list[Task]:
        return [task for task in self.tasks if include_completed or not task.completed]

    def get(self, task_id: int | str) -> Task:
        parsed_id = validate_task_id(task_id)
        for task in self.tasks:
            if task.id == parsed_id:
                return task
        raise TaskNotFoundError(f"task {parsed_id} was not found")

    def update(self, task_id: int | str, *, title: str | None = None, priority: str | None = None,
               due_date: str | None = None, clear_due_date: bool = False) -> Task:
        task = self.get(task_id)
        if title is not None:
            task.title = validate_title(title)
        if priority is not None:
            task.priority = validate_priority(priority)
        if clear_due_date and due_date is not None:
            raise ValidationError("use either --due or --clear-due, not both")
        if clear_due_date:
            task.due_date = None
        elif due_date is not None:
            task.due_date = validate_due_date(due_date)
        self._save()
        return task

    def complete(self, task_id: int | str) -> Task:
        task = self.get(task_id)
        task.mark_complete()
        self._save()
        return task

    def delete(self, task_id: int | str) -> Task:
        task = self.get(task_id)
        self.tasks.remove(task)
        self._save()
        return task


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Manage tasks stored in a JSON file.")
    parser.add_argument("--data-file", default="tasks.json", help="path to the JSON data file")
    commands = parser.add_subparsers(dest="command", required=True)

    add = commands.add_parser("add", help="create a task")
    add.add_argument("title")
    add.add_argument("--priority", choices=VALID_PRIORITIES, default="medium")
    add.add_argument("--due", dest="due_date")

    listing = commands.add_parser("list", help="list tasks")
    listing.add_argument("--active-only", action="store_true")

    show = commands.add_parser("show", help="show one task")
    show.add_argument("task_id", type=int)

    update = commands.add_parser("update", help="update a task")
    update.add_argument("task_id", type=int)
    update.add_argument("--title")
    update.add_argument("--priority", choices=VALID_PRIORITIES)
    update.add_argument("--due", dest="due_date")
    update.add_argument("--clear-due", action="store_true")

    complete = commands.add_parser("complete", help="mark a task complete")
    complete.add_argument("task_id", type=int)

    delete = commands.add_parser("delete", help="delete a task")
    delete.add_argument("task_id", type=int)
    return parser


def format_task(task: Task) -> str:
    status = "x" if task.completed else " "
    due = task.due_date or "none"
    return f"[{status}] {task.id}: {task.title} (priority: {task.priority}, due: {due})"


def run_cli(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        service = TaskService(JsonTaskRepository(args.data_file))
        if args.command == "add":
            print(f"Created {format_task(service.create(args.title, args.priority, args.due_date))}")
        elif args.command == "list":
            tasks = service.list(not args.active_only)
            print("No tasks found." if not tasks else "\n".join(format_task(task) for task in tasks))
        elif args.command == "show":
            print(format_task(service.get(args.task_id)))
        elif args.command == "update":
            if args.title is None and args.priority is None and args.due_date is None and not args.clear_due:
                raise ValidationError("provide at least one field to update")
            print(f"Updated {format_task(service.update(args.task_id, title=args.title, priority=args.priority, due_date=args.due_date, clear_due_date=args.clear_due))}")
        elif args.command == "complete":
            print(f"Completed {format_task(service.complete(args.task_id))}")
        elif args.command == "delete":
            print(f"Deleted task {service.delete(args.task_id).id}")
        return 0
    except TaskManagerError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(run_cli())

