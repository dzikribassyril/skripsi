"""Dashboard source lookup and revision listing checks; no Streamlit import required."""

import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from rps_analyzer.storage import SnapshotStore

FIXTURE = ROOT / "data" / "fixtures" / "rps-perancangan-basis-data.json"


def find_source(payload, item_id):
    for course in payload["mata_kuliah"]:
        for cpmk in course["cpmk"]:
            if cpmk["id"] == item_id:
                return cpmk["teks"]
            for sub in cpmk["sub_cpmk"]:
                if sub["id"] == item_id:
                    return sub["teks"]
                for index, material in enumerate(sub["materi"]):
                    if f"{sub['id']}:materi:{index}" == item_id:
                        return material
    return None


def main():
    labels = {"ALIGNED": "Selaras", "PARTIAL": "Sebagian selaras", "NOT_ALIGNED": "Tidak selaras", "NE": "Belum dapat dinilai", "ERROR": "Gagal diproses"}
    source = (ROOT / "src" / "rps_analyzer" / "dashboard.py").read_text(encoding="utf-8")
    assert all(f'"{key}": "{value}"' in source for key, value in labels.items())
    assert "_component_text" in source and "cell['item_id']} ·" not in source
    assert "CPMK {record.get('cpmk_id'" not in source and "Run: {result['run_id']}" not in source
    assert 'f"CPMK {index:02d}"' in source and '— {_alignment_label(label)}' in source
    payload = json.loads(FIXTURE.read_text(encoding="utf-8"))
    assert find_source(payload, "CPMK-01") == payload["mata_kuliah"][0]["cpmk"][0]["teks"]
    assert find_source(payload, "CPMK-01-SUB-01") == payload["mata_kuliah"][0]["cpmk"][0]["sub_cpmk"][0]["teks"]
    assert find_source(payload, "CPMK-01-SUB-01:materi:0") == payload["mata_kuliah"][0]["cpmk"][0]["sub_cpmk"][0]["materi"][0]
    assert find_source(payload, "not-found") is None
    with tempfile.TemporaryDirectory() as directory:
        store = SnapshotStore(Path(directory) / "snapshots.sqlite3")
        revision = store.save(payload)
        listed = store.list_revisions()
        assert len(listed) == 1 and listed[0]["revision_id"] == revision
        assert listed[0]["nama"] == payload["mata_kuliah"][0]["nama"]
        del store
    print("Dashboard source lookup and revision listing checks passed")


if __name__ == "__main__":
    main()
