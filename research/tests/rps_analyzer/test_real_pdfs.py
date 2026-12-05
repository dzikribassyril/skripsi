"""Regression over the real RPS PDFs in data/raw/rps_web/pdf.

These are extraction candidates, not verified transcriptions: the test asserts
what the engine guarantees (grounded evidence, stable identity, valid schema),
not that every row was read perfectly.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

from rps_analyzer.extraction import extract_document, to_canonical
from rps_analyzer.schema import validate_payload

PDF_DIR = Path(__file__).resolve().parents[2] / "data/raw/rps_web/pdf"

ANCHORS = {
    "bd_telkom.pdf": {"nama": "Perancangan Basis Data", "kode": "IFC21B4", "sks": 4, "semester": 3},
    "bd_unima.pdf": {"nama": "Database Programming", "kode": "5652047"},
    "pbo_darmajaya.pdf": {"nama": "Pemrograman Berorientasi Objek", "kode": "SIF21419", "sks": 4},
    "pbo_unhas.pdf": {"nama": "Pemrograman Berorientasi Obyek", "kode": "23D12120403"},
    "sd_unhas.pdf": {"nama": "Algoritma dan Struktur Data", "kode": "23D12110604", "sks": 4},
}


def _words(text: str) -> list[str]:
    return text.split()


def _grounded(text: str, source: list[str]) -> bool:
    """True when every word of `text` appears in `source`, in order, gaps allowed.

    Record text is assembled from several lines of the same row, so a plain
    substring test is wrong; order-preserving containment still rules out
    invented wording.
    """
    remaining = iter(source)
    return all(word in remaining for word in _words(text))


def check(name: str, draft: dict) -> None:
    assert draft["sha256"] and draft["pages"] > 0, name
    assert draft["blocks"], f"{name}: no text lines"
    page_words = [word for block in draft["blocks"] for word in _words(block["text"])]
    page_text = " ".join(page_words)
    best = draft["identity"]["best"]
    for field in ("nama", "universitas"):
        assert best.get(field), f"{name}: missing {field}"
        assert best[field]["value"] in page_text, f"{name}: {field} not grounded"
    for record in draft["records"]:
        assert _grounded(record["text"], page_words), f"{name}: invented record text {record['text']!r}"
        assert record["evidence"] in page_text, f"{name}: invented evidence"
    canonical = to_canonical(draft)
    assert validate_payload(canonical) == [], name
    course = canonical["mata_kuliah"][0]
    assert course["cpmk"], f"{name}: canonical has no CPMK"
    return course


def run() -> None:
    assert PDF_DIR.is_dir(), PDF_DIR
    pdfs = sorted(PDF_DIR.glob("*.pdf"))
    assert len(pdfs) == 13, f"expected 13 RPS PDFs, found {len(pdfs)}"

    for path in pdfs:
        draft = extract_document(path)
        course = check(path.name, draft)
        for field, expected in ANCHORS.get(path.name, {}).items():
            assert course[field] == expected, f"{path.name}: {field} {course[field]!r} != {expected!r}"

    # Deterministic: the same document yields the same candidates.
    first = extract_document(PDF_DIR / "bd_telkom.pdf")
    second = extract_document(PDF_DIR / "bd_telkom.pdf")
    assert first["identity"]["best"] == second["identity"]["best"]
    assert first["records"] == second["records"]

    print(f"real PDF checks passed ({len(pdfs)} documents)")


if __name__ == "__main__":
    run()