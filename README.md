# Task Manager CLI

A small command-line task manager built with Python's standard library. Tasks are stored in a JSON file and support priorities, optional due dates, completion, and full CRUD operations.

## Requirements

- Python 3.10+

## Usage

```text
python task_manager.py add "Prepare presentation" --priority high --due 2026-12-15
python task_manager.py list
python task_manager.py show 1
python task_manager.py update 1 --title "Prepare final presentation" --priority medium
python task_manager.py complete 1
python task_manager.py delete 1
```

By default data is saved to `tasks.json`. Use `--data-file` to select another file, which is useful for tests or separate task lists.

```text
python task_manager.py --data-file demo.json add "Try the app"
```

Run the test suite with:

```text
python -m unittest discover -v
```

## Design

- `Task` is the domain object and owns validation/serialization rules.
- `JsonTaskRepository` handles persistence and converts file failures into application errors.
- `TaskService` contains CRUD and completion behavior independent of the terminal UI.
- `TaskCLI` parses arguments and formats user-facing output.

The JSON file uses a versioned object containing the next ID and task records, so IDs remain stable after deletion.

