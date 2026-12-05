"""Compare the mapping pipeline with the hand-written bd_telkom fixture.

The fixture is human-authored: it fixes source typos, drops citation tails and
summarizes the bahan-kajian outline. So text equality is only expected where
the document is unambiguous; elsewhere the test asserts structure, grounding
and agreement within a similarity threshold.
"""

import difflib
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

from rps_analyzer.extraction import extract_document
from rps_analyzer.mapping import propose, week_table
from rps_analyzer.schema import validate_payload

ROOT = Path(__file__).resolve().parents[2]
FIXTURE = ROOT / "data/fixtures/rps-perancangan-basis-data.json"
PDF = ROOT / "data/raw/rps_web/pdf/bd_telkom.pdf"


def tokens(text: str) -> list[str]:
    return re.sub(r"[^a-z0-9]+", " ", text.lower()).split()


def contains_span(haystack: list[str], needle: list[str]) -> bool:
    """True when `needle` appears verbatim as a run of tokens."""
    span = len(needle)
    return any(haystack[i:i + span] == needle for i in range(len(haystack) - span + 1))


def run() -> None:
    fixture = json.loads(FIXTURE.read_text(encoding="utf-8"))
    assert validate_payload(fixture) == [], "the hand-written fixture must satisfy the schema"

    draft = extract_document(PDF)
    proposal = propose(draft)
    canonical = proposal["canonical"]
    assert validate_payload(canonical) == []

    expected = fixture["mata_kuliah"][0]
    course = canonical["mata_kuliah"][0]
    for field in ("nama", "kode", "sks", "semester"):
        if expected[field] is not None:  # the fixture leaves unknown fields null
            assert course[field] == expected[field], f"{field}: {course[field]!r} != {expected[field]!r}"
    # Values the fixture omitted but the document states in its header row.
    assert (course["kode"], course["sks"], course["semester"]) == ("IFC21B4", 4, 3)
    assert course["universitas"].lower() == expected["universitas"].lower()
    # The fixture leaves the study programme empty; the document states it.
    assert course["program_studi"] and course["program_studi"].upper() in " ".join(
        block["text"] for block in draft["blocks"]).upper()

    assert [cpmk["id"] for cpmk in course["cpmk"]] == [cpmk["id"] for cpmk in expected["cpmk"]]
    for mine, theirs in zip(course["cpmk"], expected["cpmk"]):
        assert [sub["id"] for sub in mine["sub_cpmk"]] == [sub["id"] for sub in theirs["sub_cpmk"]], mine["id"]
        ratio = difflib.SequenceMatcher(None, mine["teks"], theirs["teks"]).ratio()
        assert ratio > 0.9, f"{mine['id']} text ratio {ratio:.2f}"
        for a, b in zip(mine["sub_cpmk"], theirs["sub_cpmk"]):
            assert a["teks"] == b["teks"], f"{a['id']}: {a['teks']!r}"

    # Every materi entry must exist in the document text, token for token.
    source = tokens(" ".join(block["text"] for block in draft["blocks"]))
    for cpmk in course["cpmk"]:
        for sub in cpmk["sub_cpmk"]:
            assert sub["materi"], f"{sub['id']}: no materi mapped"
            for entry in sub["materi"]:
                assert contains_span(source, tokens(entry)), f"{sub['id']}: invented materi {entry!r}"

    assert set(course["cpmk"][0]["sub_cpmk"][0]["metode"]) == set(
        expected["cpmk"][0]["sub_cpmk"][0]["metode"]), proposal["report"]["metode"]

    report = proposal["report"]
    assert report["alignment"] == "ordinal" and report["aligned"] == 10, report
    assert not report["subs_without_parent"], report

    # Deterministic mapping: no hidden state, same document same payload.
    assert propose(extract_document(PDF))["canonical"] == canonical

    # The weekly-table reader uses the document's own column edges; every cell
    # it returns must exist in the document text.
    rows = week_table(draft["blocks"], draft.get("path"))
    assert [row["week"] for row in rows] == [1, 2, 3, 6, 7, 8, 11, 12, 13, 16], rows
    assert rows[0]["sub"] and rows[0]["materi"]
    assert "Ceramah" in rows[0]["metode"]
    for value in rows[0]["materi"] + rows[0]["metode"] + [rows[0]["sub"]]:
        assert contains_span(source, tokens(value)), f"week 1: invented {value!r}"

    class Stub:
        def generate_json(self, task, payload, **_):
            assert task == "rps_mapping"
            return {
                "align": [{"sub_code": "L10", "topic_no": 5, "quote": "Merancang dan membuat aplikasi"}],
                "materi": [{"topic_no": 5, "ringkasan": "Normalisasi data", "quote": "Normalisasi Data"},],
                "metode": ["Ceramah", "Praktikum", "Karangan"],
            }

    refined = propose(draft, adapter=Stub(), authorized=True)
    assert refined["report"]["alignment"] == "model"
    assert refined["model_items"][0]["code"] == "L10"
    assert refined["canonical"]["mata_kuliah"][0]["cpmk"][2]["sub_cpmk"][0]["materi"] == ["Normalisasi data"]
    assert set(refined["report"]["metode"]) == {"Ceramah", "Praktikum", "Karangan"}

    try:
        propose(draft, adapter=Stub())
        raise AssertionError("model used without authorization")
    except PermissionError:
        pass

    print("bd_telkom fixture mapping checks passed")


if __name__ == "__main__":
    run()