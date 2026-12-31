"""Task model."""
from dataclasses import dataclass
from datetime import date
from enum import Enum
from typing import Optional


class Status(str, Enum):
    TODO = "todo"
    IN_PROGRESS = "in_progress"
    DONE = "done"

    @classmethod
    def parse(cls, value: str) -> "Status":
        """Parse a status name, with an error message listing valid values."""
        try:
            return cls(value.strip().lower())
        except (AttributeError, ValueError):
            valid = ", ".join(s.value for s in cls)
            raise ValueError(f"invalid status {value!r}; expected one of: {valid}") from None


@dataclass
class Task:
    id: int
    title: str
    status: Status = Status.TODO
    due_date: Optional[date] = None

    def is_overdue(self, today: date) -> bool:
        """A task is overdue when it is not done and its due date has passed."""
        return self.status is not Status.DONE and self.due_date is not None and self.due_date < today

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "title": self.title,
            "status": self.status.value,
            "due_date": self.due_date.isoformat() if self.due_date else None,
        }
