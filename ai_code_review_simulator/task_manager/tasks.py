"""In-memory task storage and filtering."""
from dataclasses import dataclass
from datetime import date
from typing import Iterable, Optional, Union

from .models import Status, Task

FILTER_PARAMS = ("status", "due_from", "due_to", "overdue")


def parse_date(value: Union[date, str, None], field: str = "due_date") -> Optional[date]:
    """Accept a date, an ISO 'YYYY-MM-DD' string, or None."""
    if value is None or isinstance(value, date):
        return value
    try:
        return date.fromisoformat(value)
    except (TypeError, ValueError):
        raise ValueError(f"{field} must be a date in YYYY-MM-DD format") from None


def _parse_bool(value: Optional[str], field: str) -> bool:
    if value is None:
        return False
    lowered = value.strip().lower()
    if lowered in ("true", "1"):
        return True
    if lowered in ("false", "0"):
        return False
    raise ValueError(f"{field} must be 'true' or 'false'")


def _single(params: dict, name: str) -> Optional[str]:
    """Return the only value of a query parameter, or None if it is absent."""
    values = params.get(name)
    if not values:
        return None
    if len(values) > 1:
        raise ValueError(f"{name} may only be given once")
    return values[0]


@dataclass(frozen=True)
class TaskFilter:
    """Criteria for filter_tasks().

    Unset criteria match every task; set criteria are combined with AND.
    Date bounds are inclusive. Tasks without a due date never match a date
    bound. overdue=False means "no restriction", not "only tasks on time".
    """

    statuses: frozenset = frozenset()
    due_from: Optional[date] = None
    due_to: Optional[date] = None
    overdue: bool = False

    def __post_init__(self):
        if self.due_from and self.due_to and self.due_from > self.due_to:
            raise ValueError("due_from must be on or before due_to")

    @classmethod
    def from_query(cls, params: dict) -> "TaskFilter":
        """Build criteria from urllib.parse.parse_qs() output.

        status accepts a comma-separated list and may be repeated:
        {"status": ["todo,in_progress"], "due_to": ["2026-01-31"]}
        """
        unknown = sorted(set(params) - set(FILTER_PARAMS))
        if unknown:
            raise ValueError(
                f"unknown filter parameter(s): {', '.join(unknown)}; "
                f"allowed: {', '.join(FILTER_PARAMS)}"
            )
        statuses = frozenset(
            Status.parse(name)
            for value in params.get("status", [])
            for name in value.split(",")
        )
        return cls(
            statuses=statuses,
            due_from=parse_date(_single(params, "due_from"), "due_from"),
            due_to=parse_date(_single(params, "due_to"), "due_to"),
            overdue=_parse_bool(_single(params, "overdue"), "overdue"),
        )

    def matches(self, task: Task, today: date) -> bool:
        if self.statuses and task.status not in self.statuses:
            return False
        if (self.due_from or self.due_to) and task.due_date is None:
            return False
        if self.due_from and task.due_date < self.due_from:
            return False
        if self.due_to and task.due_date > self.due_to:
            return False
        return not self.overdue or task.is_overdue(today)


def filter_tasks(tasks: Iterable[Task], criteria: TaskFilter, today: Optional[date] = None) -> list:
    """Return the tasks matching criteria, sorted by due date (undated last), then id."""
    today = today or date.today()
    matched = [task for task in tasks if criteria.matches(task, today)]
    return sorted(matched, key=lambda t: (t.due_date is None, t.due_date or date.min, t.id))


class TaskStore:
    def __init__(self):
        self._tasks = {}
        self._next_id = 1

    def add(self, title, status=Status.TODO, due_date=None) -> Task:
        if not isinstance(title, str) or not title.strip():
            raise ValueError("title is required")
        task = Task(self._next_id, title.strip(), Status.parse(status), parse_date(due_date))
        self._tasks[task.id] = task
        self._next_id += 1
        return task

    def get(self, task_id: int) -> Optional[Task]:
        return self._tasks.get(task_id)

    def list_all(self) -> list:
        return sorted(self._tasks.values(), key=lambda t: t.id)

    def filter(self, criteria: TaskFilter, today: Optional[date] = None) -> list:
        return filter_tasks(self._tasks.values(), criteria, today)
