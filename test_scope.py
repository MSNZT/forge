"""Selection tests use in-memory tasks and read build contexts, never Docker."""
import unittest
from unittest.mock import patch

from check_scope import remember, select, selection, snapshot, ui_pages


class Selection(unittest.TestCase):
    def setUp(self):
        self.groups = {"linux": {"01", "07"}, "go": {"76"}}
        self.tasks = {
            "01-pwd": {"answer": "pwd", "goal": "Путь"},
            "01-exam": {"answer": "ls"},
            "07-stop": {"setup": "sleep 10 &"},
            "76-fn": {"go": True, "check": "go test"},
        }
        self.before = snapshot(self.tasks)

    def plan(self, scope="changed"):
        return select(scope, self.tasks, self.groups, snapshot(self.tasks), self.before)

    def test_privileged_pages_without_privileged_tasks(self):
        groups = {"containers": {"12", "59", "72"}}
        self.assertEqual(ui_pages(["containers"], ["59"], groups), ["12", "59", "72"])
        self.assertEqual(ui_pages(["59-probe"], ["59"], groups), ["59"])
        self.assertEqual(ui_pages(["changed"], ["59"], groups), [])
        self.assertEqual(ui_pages([], ["59"], groups), [])

    def test_scopes(self):
        self.assertEqual(self.plan("linux"), {"01-pwd", "01-exam", "07-stop"})
        self.assertEqual(self.plan("1"), {"01-pwd", "01-exam"})
        self.assertEqual(self.plan("07-stop"), {"07-stop"})
        with self.assertRaises(SystemExit):
            self.plan("linxu")
        with self.assertRaises(SystemExit):
            select("changed", self.tasks, self.groups, self.before, None)

    def test_combined_scopes(self):
        def plan(*scopes):
            return selection(scopes, self.tasks, self.groups, self.before, self.before)
        self.assertEqual(plan("linux", "07-stop", "go"), set(self.tasks))
        self.assertEqual(plan("01", "07-stop"), self.plan("linux"))
        with self.assertRaises(SystemExit):
            plan("changed", "go")
        with self.assertRaises(SystemExit):
            plan("linux", "missing")

    def test_text_does_not_start_containers(self):
        self.tasks["01-pwd"]["goal"] = "Новый текст"
        self.assertEqual(self.plan(), set())

    def test_new_and_changed_tasks(self):
        self.tasks["01-pwd"]["answer"] = "pwd -P"
        self.tasks["07-stop"]["setup"] = "sleep 20 &"
        self.tasks["07-new"] = {"check": "true"}
        self.assertEqual(self.plan(), {"01-pwd", "07-stop", "07-new"})

    def test_manual_run_does_not_clear_other_pending_changes(self):
        self.tasks["76-fn"]["check"] = "go vet"
        self.tasks["01-pwd"]["answer"] = "pwd -P"
        self.before = remember(self.before, snapshot(self.tasks), self.plan("linux"))
        self.assertEqual(self.plan(), {"76-fn"})

    def test_image_changes_follow_parents(self):
        import build_images
        original = build_images.context
        for changed, expected in (("go", {"76-fn"}), ("backend", {"76-fn"}),
                                  ("linux", set(self.tasks))):
            with self.subTest(image=changed), patch.object(
                build_images, "context", lambda name: b"changed" if name == changed else original(name)
            ):
                self.assertEqual(self.plan(), expected)
                if changed == "go":
                    later = remember(self.before, snapshot(self.tasks), self.plan("linux"))
                    self.assertEqual(later["images"]["go"], self.before["images"]["go"])
