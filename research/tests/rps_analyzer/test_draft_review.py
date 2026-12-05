import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
from rps_analyzer.draft_review import canonical_from_rows, rows_from_proposal
from rps_analyzer.schema import validate_payload


def run():
    canonical = {
        "mata_kuliah": [{"id": "course", "nama": "Kuliah", "universitas": "Univ", "program_studi": None, "kode": None, "sks": None, "semester": 1,
                         "dokumen": {"judul": "RPS", "uri": None, "tanggal": None, "catatan": None},
                         "cpmk": [{"id": "M1", "teks": "Tujuan", "sub_cpmk": [{"id": "L5", "teks": "Normalisasi", "materi": ["Materi"], "metode": []}]},
                                   {"id": "M2", "teks": "Tujuan lain", "sub_cpmk": []}]}]}
    rows = rows_from_proposal(canonical, [{"sub_cpmk_id": "L5", "parent_ids": ["M1", "M2"]}])
    assert len(rows["Sub-CPMK"]) == 2
    rows["Sub-CPMK"][1]["teks"] = "Normalisasi direvisi"
    rows["CPMK"][0]["teks"] = "Tujuan direvisi"
    result = canonical_from_rows(canonical["mata_kuliah"][0], rows)
    assert result["mata_kuliah"][0]["cpmk"][0]["teks"] == "Tujuan direvisi"
    assert result["mata_kuliah"][0]["cpmk"][1]["sub_cpmk"][0]["teks"] == "Normalisasi direvisi"
    assert validate_payload(result) == []


if __name__ == "__main__":
    run()
    print("draft review checks passed")
