"""Rule-based extraction tests: geometry, identity, records, model guardrails."""

import json
import sys
import tempfile
from pathlib import Path

import pymupdf
from docx import Document

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

from rps_analyzer.extraction import extract_document, extract_draft, to_canonical
from rps_analyzer.schema import validate_payload


PAGES = [
    [
        (96, "PROGRAM STUDI TEKNIK INFORMATIKA"),
        (110, "UNIVERSITAS UJI"),
        (130, "Mata Kuliah"),
        (146, "Pemrograman Dasar"),
        (160, "Kode MK"),
        (176, "IFC01"),
        (190, "Bobot (sks)"),
        (206, "T=2"),
        (220, "P=1"),
        (250, "CPMK"),
        (266, "CPMK-1: Mampu menulis program sederhana"),
        (282, "CPMK-2: Mampu menguji program"),
        (298, "SUB-CPMK (L)"),
        (312, "SUB-CPMK1: Mampu mendeklarasikan variabel (CPMK-1)"),
    ],
]


def make_pdf(directory: str) -> Path:
    path = Path(directory) / "contoh.pdf"
    document = pymupdf.open()
    page = document.new_page()
    for y, text in PAGES[0]:
        page.insert_text((72, y), text)
    document.save(path)
    document.close()
    return path


def make_docx(directory: str) -> Path:
    path = Path(directory) / "contoh.docx"
    document = Document()
    table = document.add_table(rows=2, cols=2)
    table.cell(0, 0).text = "Mata Kuliah"
    table.cell(0, 1).text = "Kode MK"
    table.cell(1, 0).text = "Basis Data"
    table.cell(1, 1).text = "IFC02"
    document.add_paragraph("CPMK-1: Mampu merancang skema basis data")
    document.save(path)
    return path


class Stub:
    def __init__(self, response):
        self.response = response

    def generate_json(self, *_args, **_kwargs):
        if isinstance(self.response, Exception):
            raise self.response
        return self.response


def run() -> None:
    with tempfile.TemporaryDirectory() as directory:
        pdf = make_pdf(directory)
        original = pdf.read_bytes()

        draft = extract_document(pdf)
        assert pdf.read_bytes() == original, "extraction must never modify the source"
        description = draft["identity"]["best"]
        assert description["nama"]["value"] == "Pemrograman Dasar"
        assert description["kode"]["value"] == "IFC01"
        assert description["universitas"]["value"] == "UNIVERSITAS UJI"
        assert description["prodi"]["value"] == "TEKNIK INFORMATIKA"

        records = {record["code"]: record for record in draft["records"]}
        assert records["CPMK1"]["text"] == "Mampu menulis program sederhana"
        assert records["CPMK2"]["kind"] == "CPMK"

        # Every reported value must be visible in the document text; no invention.
        page_text = " ".join(line["text"] for line in draft["blocks"])
        for record in draft["records"]:
            assert record["text"] in page_text, record
            assert record["evidence"] in page_text, record

        canonical = to_canonical(draft)
        assert validate_payload(canonical) == []
        course = canonical["mata_kuliah"][0]
        assert [cpmk["id"] for cpmk in course["cpmk"]] == ["CPMK1", "CPMK2"]
        assert course["sks"] == 2

        # Unsupported formats are refused, not guessed at.
        other = Path(directory) / "catatan.txt"
        other.write_text("bukan RPS", encoding="utf-8")
        try:
            extract_document(other)
            raise AssertionError("unsupported suffix accepted")
        except ValueError:
            pass

        # Document text may only be sent to a model with explicit authorization.
        stub = Stub({"align": [{"sub_code": "SUB-CPMK1", "topic_no": 1,
                                "quote": "Mampu mendeklarasikan variabel"}],
                     "materi": [{"topic_no": 1, "ringkasan": "Variabel dan tipe data",
                                 "quote": "Mampu menguji program"},
                                {"topic_no": 2, "ringkasan": "Karangan", "quote": "kalimat karangan"}]})
        try:
            extract_draft(pdf, adapter=stub, authorized=False)
            raise AssertionError("model call without authorization")
        except PermissionError:
            pass

        authorized = extract_draft(pdf, adapter=stub, authorized=True)
        # Ungrounded model claims are dropped and reported, never repaired.
        assert [item["component"] for item in authorized["model_candidates"]] == ["Sub-CPMK", "Bahan Kajian"]
        assert authorized["mapping_report"]["model_dropped"], authorized["mapping_report"]
        subs = authorized["canonical_proposal"]["mata_kuliah"][0]["cpmk"][0]["sub_cpmk"]
        assert subs[0]["id"] == "CPMK-01-SUB-01"
        assert subs[0]["teks"] == "Mampu mendeklarasikan variabel"
        assert subs[0]["materi"] == ["Variabel dan tipe data"], subs[0]

        failed = extract_draft(pdf, adapter=Stub(TimeoutError("timeout")), authorized=True)
        assert any("Model gagal" in warning for warning in failed["warnings"])
        assert failed["records"], "model failure must not drop rule candidates"
        assert failed["canonical_proposal"]["mata_kuliah"][0]["cpmk"], "rules still map without a model"

        docx = make_docx(directory)
        docx_draft = extract_document(docx)
        assert docx_draft["blocks"], "DOCX paragraphs and cells must be read"
        assert any(record["code"] == "CPMK1" for record in docx_draft["records"])
        assert docx_draft["tables"][0]["rows"][0] == ["Mata Kuliah", "Kode MK"]

    print("extraction rule checks passed")


if __name__ == "__main__":
    run()