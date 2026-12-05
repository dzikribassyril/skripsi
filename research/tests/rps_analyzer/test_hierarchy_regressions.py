import unittest

from rps_analyzer.layer3_hierarchy import execute


def snapshot(university, blank=False):
    return {"mata_kuliah": [{"id": university, "universitas": university, "cpmk": [{"id": "C", "teks": "" if blank else "Outcome", "sub_cpmk": [{"id": "S", "teks": "Detail", "materi": ["Topic"]}]}]}]}


class Adapter:
    def __init__(self, label):
        self.label = label
        self.calls = 0

    def generate_json(self, name, task, config):
        self.calls += 1
        if self.label == "ERROR":
            raise ValueError("invalid")
        return {**{key: task[key] for key in ("left_id", "right_id", "component")}, "label": self.label, "reason": "test", "evidence": [{"item_id": task["left_id"], "quote": task["left_text"]}, {"item_id": task["right_id"], "quote": task["right_text"]}]}


class HierarchyRegressionTests(unittest.TestCase):
    def test_blank_parent_records_skipped_descendants(self):
        adapter = Adapter("SETARA")
        result = execute(snapshot("A", True), snapshot("B"), adapter, authorized=True)
        self.assertEqual(adapter.calls, 0)
        self.assertEqual([row["label"] for row in result["pairs"]], ["SKIPPED"] * 3)

    def test_error_skips_and_override_different_descends(self):
        adapter = Adapter("ERROR")
        result = execute(snapshot("A"), snapshot("B"), adapter, authorized=True, override_different=True)
        self.assertEqual([row["label"] for row in result["pairs"]], ["ERROR", "SKIPPED", "SKIPPED"])
        adapter = Adapter("BERBEDA")
        result = execute(snapshot("A"), snapshot("B"), adapter, authorized=True, override_different=True)
        self.assertEqual(adapter.calls, 3)
        self.assertEqual(result["coverage"], "not_examined")


if __name__ == "__main__":
    unittest.main()
