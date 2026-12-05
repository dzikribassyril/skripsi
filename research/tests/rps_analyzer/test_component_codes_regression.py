import copy
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
from rps_analyzer.draft_review import canonical_from_rows, component_codes, rows_from_proposal
from rps_analyzer.storage import SnapshotStore


class ComponentCodeRegression(unittest.TestCase):
    def test_reparent_and_roundtrip(self):
        course = {"id": "course", "nama": "Course", "universitas": "University", "program_studi": None, "kode": None, "sks": None, "semester": None, "dokumen": {"judul": "RPS", "uri": None, "tanggal": None, "catatan": None}, "extra": 5, "cpmk": [
            {"id": "a", "kode": "ORIGINAL", "teks": "A", "extra": 7, "sub_cpmk": [{"id": "s", "kode": "SUB-ORIGINAL", "teks": "S", "materi": ["Material"], "metode": [], "extra": 8}]},
            {"id": "b", "teks": "B", "sub_cpmk": []}]}
        rows = rows_from_proposal({"mata_kuliah": [course]}, [])
        codes = component_codes(rows)
        sub = rows["Sub-CPMK"][0]
        material = rows["Bahan Kajian"][0]
        self.assertEqual(codes["Sub-CPMK"][sub["id"]], "CPMK-01-SUB-01")
        self.assertEqual(codes["Bahan Kajian"][material["id"]], "CPMK-01-SUB-01-BK-01")
        sub["induk"] = rows["CPMK"][1]["id"]
        rows["CPMK"].pop(0)
        rows["CPMK"].append({"id": "new", "teks": "New", "induk": ""})
        self.assertEqual(sub["id"], "s")
        self.assertEqual(component_codes(rows)["Sub-CPMK"]["s"], "CPMK-01-SUB-01")
        payload = canonical_from_rows(copy.deepcopy(course), rows)
        moved = payload["mata_kuliah"][0]["cpmk"][0]["sub_cpmk"][0]
        self.assertEqual((moved["id"], moved["kode"], moved["extra"], moved["materi"]), ("s", "SUB-ORIGINAL", 8, ["Material"]))
        with tempfile.TemporaryDirectory() as directory:
            store = SnapshotStore(Path(directory) / "test.sqlite")
            revision = store.save(payload)
            self.assertEqual(store.load(revision), payload)
        sub["induk"] = "missing"
        with self.assertRaises(ValueError):
            canonical_from_rows(course, rows)


if __name__ == "__main__":
    unittest.main()
