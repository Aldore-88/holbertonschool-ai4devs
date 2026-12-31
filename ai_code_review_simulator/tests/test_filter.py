"""Tests for task filtering: filter_tasks(), TaskFilter and GET /tasks/filter."""
import unittest
from datetime import date

from task_manager.models import Status
from task_manager.tasks import TaskFilter, TaskStore, filter_tasks
from tests.helpers import ApiServer

TODAY = date(2026, 1, 15)


def make_store():
    store = TaskStore()
    store.add("Write spec", "done", "2026-01-10")             # 1: past due but done
    store.add("Fix login bug", "todo", "2026-01-12")          # 2: overdue
    store.add("Review PR", "in_progress", "2026-01-15")       # 3: due today
    store.add("Plan sprint", "todo", "2026-01-20")            # 4: future
    store.add("Refactor tests", "in_progress")                # 5: no due date
    store.add("Update docs", "todo", "2026-01-12")            # 6: overdue, same date as 2
    return store


def ids(tasks):
    return [task.id for task in tasks]


class FilterTasksTests(unittest.TestCase):
    def setUp(self):
        self.store = make_store()

    def run_filter(self, **criteria):
        return ids(filter_tasks(self.store.list_all(), TaskFilter(**criteria), today=TODAY))

    def test_empty_filter_returns_all_sorted_by_due_date_undated_last(self):
        self.assertEqual(self.run_filter(), [1, 2, 6, 3, 4, 5])

    def test_filter_by_one_or_more_statuses(self):
        self.assertEqual(self.run_filter(statuses=frozenset({Status.TODO})), [2, 6, 4])
        self.assertEqual(
            self.run_filter(statuses=frozenset({Status.TODO, Status.IN_PROGRESS})), [2, 6, 3, 4, 5]
        )

    def test_date_range_is_inclusive_and_excludes_undated_tasks(self):
        self.assertEqual(self.run_filter(due_from=date(2026, 1, 12), due_to=TODAY), [2, 6, 3])
        self.assertEqual(self.run_filter(due_to=date(2026, 1, 31)), [1, 2, 6, 3, 4])

    def test_overdue_excludes_done_and_due_today(self):
        self.assertEqual(self.run_filter(overdue=True), [2, 6])

    def test_criteria_are_combined_with_and(self):
        self.assertEqual(self.run_filter(statuses=frozenset({Status.TODO}), due_from=date(2026, 1, 13)), [4])
        self.assertEqual(self.run_filter(statuses=frozenset({Status.IN_PROGRESS}), overdue=True), [])

    def test_store_filter_matches_filter_tasks(self):
        criteria = TaskFilter(overdue=True)
        self.assertEqual(ids(self.store.filter(criteria, today=TODAY)), self.run_filter(overdue=True))

    def test_task_is_overdue(self):
        task = self.store.get(2)
        self.assertFalse(task.is_overdue(date(2026, 1, 12)))  # due today is not overdue
        self.assertTrue(task.is_overdue(date(2026, 1, 13)))
        self.assertFalse(self.store.get(5).is_overdue(TODAY))  # no due date


class TaskFilterFromQueryTests(unittest.TestCase):
    def test_parses_all_parameters(self):
        criteria = TaskFilter.from_query({
            "status": ["TODO, in_progress", "done"],  # comma list, repeated, any case
            "due_from": ["2026-01-01"],
            "due_to": ["2026-01-31"],
            "overdue": ["true"],
        })
        self.assertEqual(criteria, TaskFilter(
            statuses=frozenset(Status), due_from=date(2026, 1, 1), due_to=date(2026, 1, 31), overdue=True
        ))

    def test_no_parameters_means_no_restriction(self):
        self.assertEqual(TaskFilter.from_query({}), TaskFilter())

    def test_rejects_invalid_parameters(self):
        cases = {
            "unknown parameter": ({"priority": ["high"]}, "unknown filter parameter"),
            "invalid status": ({"status": ["blocked"]}, "invalid status 'blocked'"),
            "empty status": ({"status": [""]}, "invalid status ''"),
            "bad date": ({"due_from": ["15/01/2026"]}, "due_from must be a date"),
            "repeated date": ({"due_to": ["2026-01-01", "2026-02-01"]}, "due_to may only be given once"),
            "bad boolean": ({"overdue": ["yes"]}, "overdue must be 'true' or 'false'"),
            "inverted range": ({"due_from": ["2026-02-01"], "due_to": ["2026-01-01"]}, "due_from must be on or before"),
        }
        for name, (params, message) in cases.items():
            with self.subTest(name):
                with self.assertRaisesRegex(ValueError, message):
                    TaskFilter.from_query(params)

    def test_store_add_accepts_status_in_any_case(self):
        self.assertEqual(TaskStore().add("Task", " In_Progress ").status, Status.IN_PROGRESS)


class FilterApiTests(unittest.TestCase):
    def setUp(self):
        self.api = ApiServer(make_store(), clock=lambda: TODAY)

    def tearDown(self):
        self.api.close()

    def test_filter_endpoint_returns_matching_tasks(self):
        status, body = self.api.request("GET", "/tasks/filter?status=todo&overdue=true")
        self.assertEqual(status, 200)
        self.assertEqual(body, [
            {"id": 2, "title": "Fix login bug", "status": "todo", "due_date": "2026-01-12"},
            {"id": 6, "title": "Update docs", "status": "todo", "due_date": "2026-01-12"},
        ])

    def test_filter_endpoint_url_encoded_status_list(self):
        status, body = self.api.request("GET", "/tasks/filter?status=TODO%2C%20in_progress&due_to=2026-01-15")
        self.assertEqual((status, [task["id"] for task in body]), (200, [2, 6, 3]))

    def test_filter_endpoint_without_parameters_returns_all(self):
        status, body = self.api.request("GET", "/tasks/filter")
        self.assertEqual((status, [task["id"] for task in body]), (200, [1, 2, 6, 3, 4, 5]))

    def test_filter_endpoint_invalid_parameter_returns_400(self):
        status, body = self.api.request("GET", "/tasks/filter?due_from=tomorrow")
        self.assertEqual(status, 400)
        self.assertEqual(body, {"error": "due_from must be a date in YYYY-MM-DD format"})


if __name__ == "__main__":
    unittest.main()
