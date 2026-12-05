import unittest

from rps_analyzer.draft_review import canonical_from_rows, rows_from_proposal


class ReviewRegressionTests(unittest.TestCase):
    def test_missing_source_code_and_local_parent_id(self):
        rows = {
            "CPMK": [{"id": "local", "kode": "CPMK-1", "teks": "parent"}],
            "Sub-CPMK": [{"id": "sub", "teks": "child", "induk": "local"}],
            "Bahan Kajian": [{"id": "material", "teks": "topic", "induk": "sub"}],
        }
        course = canonical_from_rows({"id": "course"}, rows)["mata_kuliah"][0]
        self.assertEqual(course["cpmk"][0]["sub_cpmk"][0]["materi"], ["topic"])

    def test_preserves_fields_and_does_not_invent_relations(self):
        sub = {"id": "s", "teks": "child", "materi": ["topic"], "metode": ["diskusi"], "extra": 4}
        course = {"id": "c", "cpmk": [{"id": "p", "teks": "parent", "sub_cpmk": [sub], "extra": 3}, {"id": "q", "teks": "other", "sub_cpmk": []}]}
        rows = rows_from_proposal({"mata_kuliah": [course]}, [{"sub_cpmk_id": "s", "parent_ids": ["q"]}])
        self.assertEqual(len(rows["Sub-CPMK"]), 1)
        self.assertEqual(canonical_from_rows(course, rows)["mata_kuliah"][0], course)

    def test_unlinked_and_duplicate_rows_are_rejected(self):
        rows = {"CPMK": [], "Sub-CPMK": [{"id": "x", "teks": "child", "induk": ""}], "Bahan Kajian": []}
        with self.assertRaises(ValueError):
            canonical_from_rows({}, rows)
        rows["Sub-CPMK"].append(dict(rows["Sub-CPMK"][0]))
        with self.assertRaisesRegex(ValueError, "unik"):
            canonical_from_rows({}, rows)


if __name__ == "__main__":
    unittest.main()
