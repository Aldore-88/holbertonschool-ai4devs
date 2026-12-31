"""Tests for the existing task store and API (before the filtering feature)."""
import unittest
from datetime import date

from task_manager.models import Status
from task_manager.tasks import TaskStore
from tests.helpers import ApiServer


class TaskStoreTests(unittest.TestCase):
    def setUp(self):
        self.store = TaskStore()

    def test_add_assigns_incrementing_ids_and_defaults(self):
        first = self.store.add("Write spec")
        second = self.store.add("Review spec", "in_progress", "2026-01-15")
        self.assertEqual((first.id, second.id), (1, 2))
        self.assertEqual(first.status, Status.TODO)
        self.assertIsNone(first.due_date)
        self.assertEqual(second.due_date, date(2026, 1, 15))

    def test_get_and_list_all(self):
        task = self.store.add("Deploy")
        self.assertIs(self.store.get(task.id), task)
        self.assertIsNone(self.store.get(999))
        self.assertEqual(self.store.list_all(), [task])

    def test_add_rejects_invalid_input(self):
        for args in [("",), ("   ",), (None,), ("Task", "blocked"), ("Task", "todo", "31/01/2026")]:
            with self.subTest(args=args):
                with self.assertRaises(ValueError):
                    self.store.add(*args)

    def test_to_dict(self):
        task = self.store.add("Ship", "done", "2026-02-01")
        self.assertEqual(task.to_dict(), {"id": 1, "title": "Ship", "status": "done", "due_date": "2026-02-01"})


class TaskApiTests(unittest.TestCase):
    def setUp(self):
        self.api = ApiServer(TaskStore())

    def tearDown(self):
        self.api.close()

    def test_post_then_get_tasks(self):
        status, created = self.api.request("POST", "/tasks", {"title": "Plan sprint", "due_date": "2026-01-10"})
        self.assertEqual(status, 201)
        self.assertEqual(created["id"], 1)
        self.assertEqual(self.api.request("GET", "/tasks"), (200, [created]))

    def test_post_invalid_body_returns_400(self):
        for body in [{"title": ""}, {"title": "x", "status": "nope"}, ["not", "an", "object"]]:
            with self.subTest(body=body):
                status, payload = self.api.request("POST", "/tasks", body)
                self.assertEqual(status, 400)
                self.assertIn("error", payload)

    def test_unknown_path_returns_404(self):
        self.assertEqual(self.api.request("GET", "/nope")[0], 404)
        self.assertEqual(self.api.request("POST", "/nope", {})[0], 404)


if __name__ == "__main__":
    unittest.main()
