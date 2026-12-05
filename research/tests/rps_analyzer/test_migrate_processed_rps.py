"""Legacy processed RPS mapping preserves source text and flags invalid blanks."""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from rps_analyzer.migrate_processed_rps import map_course
from rps_analyzer.schema import ValidationError, validate_payload


def main():
    data = json.loads((ROOT / "data" / "processed" / "rps_database.json").read_text(encoding="utf-8"))
    source = data["mata_kuliah"][2]
    mapped = {"mata_kuliah": [map_course(source, course_index=2)]}
    assert validate_payload(mapped) == []
    result = mapped["mata_kuliah"][0]
    assert result["universitas"] == source["universitas"]
    assert result["cpmk"][0]["teks"] == source["cpmk"][0]["teks"]
    assert result["cpmk"][0]["sub_cpmk"][0]["materi"][0] == source["cpmk"][0]["sub_cpmk"][0]["materi"][0]["teks"]
    invalid_source = data["mata_kuliah"][1]
    invalid = {"mata_kuliah": [map_course(invalid_source, course_index=1)]}
    try:
        validate_payload(invalid)
    except ValidationError as error:
        assert "expected nonblank string" in str(error)
    else:
        raise AssertionError("Blank source outcome must not be silently discarded")
    print("Processed RPS mapping preserves text and rejects blank source row")


if __name__ == "__main__":
    main()
