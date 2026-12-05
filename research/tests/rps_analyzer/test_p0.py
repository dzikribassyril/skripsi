"""P0 schema and SQLite snapshot checks; run directly with Python."""

import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from rps_analyzer.schema import ValidationError, validate_payload
from rps_analyzer.storage import SnapshotStore


FIXTURE = ROOT / "data" / "fixtures" / "rps-perancangan-basis-data.json"


def main() -> None:
    payload = json.loads(FIXTURE.read_text(encoding="utf-8"))
    assert validate_payload(payload) == []

    invalid_cases = []
    missing = json.loads(json.dumps(payload))
    del missing["mata_kuliah"][0]["dokumen"]["judul"]
    invalid_cases.append((missing, ".dokumen"))

    duplicate_course = json.loads(json.dumps(payload))
    duplicate_course["mata_kuliah"].append(json.loads(json.dumps(duplicate_course["mata_kuliah"][0])))
    invalid_cases.append((duplicate_course, "duplicate course ID"))

    duplicate_item = json.loads(json.dumps(payload))
    duplicate_item["mata_kuliah"][0]["cpmk"].append(json.loads(json.dumps(duplicate_item["mata_kuliah"][0]["cpmk"][0])))
    invalid_cases.append((duplicate_item, "duplicate CPMK ID"))

    unknown = json.loads(json.dumps(payload))
    unknown["future_field"] = True
    assert any("unknown field" in warning for warning in validate_payload(unknown))

    blank = json.loads(json.dumps(payload))
    blank["mata_kuliah"][0]["cpmk"][0]["teks"] = "  "
    invalid_cases.append((blank, ".teks"))

    for invalid, expected in invalid_cases:
        try:
            validate_payload(invalid)
        except ValidationError as error:
            assert expected in str(error), str(error)
        else:
            raise AssertionError(f"Expected validation failure containing {expected!r}")

    with tempfile.TemporaryDirectory() as directory:
        database = Path(directory) / "test.sqlite3"
        store = SnapshotStore(database)
        revision_id = store.save(payload)
        assert store.load(revision_id) == payload
        assert store.save(payload) != revision_id
        try:
            store.load("missing-revision")
        except KeyError:
            pass
        else:
            raise AssertionError("Missing revision must raise KeyError")
        del store
        import gc
        gc.collect()
        database.unlink()

    print("P0 schema and SQLite checks passed")


if __name__ == "__main__":
    main()
