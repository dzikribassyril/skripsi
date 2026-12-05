import unittest

from rps_analyzer.layer3_hierarchy import execute


def snapshot(university, course_id):
    return {"mata_kuliah": [{"id": course_id, "universitas": university, "cpmk": [
        {"id": "C1", "teks": "Outcome", "sub_cpmk": [
            {"id": "S1", "teks": "Detail", "materi": ["Topic"]}]}]}]}


class Adapter:
    def __init__(self, labels):
        self.labels = iter(labels)
        self.calls = 0

    def generate_json(self, name, task, config):
        self.calls += 1
        label = next(self.labels)
        if label == "ERROR":
            raise ValueError("invalid")
        return {**{k: task[k] for k in ("left_id", "right_id", "component")},
                "label": label, "reason": "test", "evidence": [] if label == "NE" else [
                    {"item_id": task["left_id"], "quote": task["left_text"]},
                    {"item_id": task["right_id"], "quote": task["right_text"]}]}


class HierarchyTests(unittest.TestCase):
    def setUp(self):
        self.left, self.right = snapshot("A", "A"), snapshot("B", "B")

    def run_plan(self, labels):
        adapter = Adapter(labels)
        result = execute(self.left, self.right, adapter, authorized=True)
        return result, adapter.calls

    def test_related_descends_and_ne_continues(self):
        result, calls = self.run_plan(["SETARA", "NE", "BERKAITAN"])
        self.assertEqual(calls, 3)
        self.assertEqual([x["component"] for x in result["pairs"]], ["cpmk", "sub_cpmk", "materi"])
        self.assertEqual(result["coverage"], "not_examined")

    def test_different_skips_children(self):
        result, calls = self.run_plan(["BERBEDA"])
        self.assertEqual(calls, 1)
        self.assertEqual(result["pairs"][0]["children_status"], "not_examined")

    def test_error_retried_and_children_not_examined(self):
        result, calls = self.run_plan(["ERROR", "ERROR"])
        self.assertEqual(calls, 2)
        self.assertEqual(result["pairs"][0]["label"], "ERROR")
        self.assertEqual(result["pairs"][0]["children_status"], "not_examined")

    def test_consent_required(self):
        with self.assertRaises(PermissionError):
            execute(self.left, self.right, Adapter([]))


if __name__ == "__main__":
    unittest.main()
