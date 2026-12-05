"""Audit kecocokan heuristik empat komponen terhadap tiga dokumen simulasi."""
import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT_ROOT / "src" / "extraction"))

from rps_components import extract_components, similarity
from rps_extract import extract_docx

data_dir = PROJECT_ROOT / "data"
truth = json.loads((data_dir / "processed" / "ground_truth_komponen_contoh.json").read_text(encoding="utf-8"))
sim_dir = data_dir / "raw" / "simulasi"
files = {"A": "RPS_Simulasi_A_Standar.docx", "B": "RPS_Simulasi_B_Tabel.docx",
         "C": "RPS_Simulasi_C_Naratif.docx"}
missing = [name for name in files.values() if not (sim_dir / name).exists()]
if missing:
    raise SystemExit(
        "Dokumen simulasi tidak ditemukan di data/raw/simulasi: " + ", ".join(missing)
    )
for key, name in files.items():
    blocks, _, _ = extract_docx(sim_dir / name)
    records, _ = extract_components(blocks)
    print(name)
    for component in ("CPMK", "Sub-CPMK", "Bahan Kajian", "Metode Pembelajaran"):
        expected = truth[key][component]
        found = [r for r in records if r["component"] == component]
        used = set()
        missed = []
        for item in expected:
            choices = [(similarity(item, r["text"]), i) for i, r in enumerate(found) if i not in used]
            score, index = max(choices, default=(0, None))
            if score >= 0.6:
                used.add(index)
            else:
                missed.append(item)
        print(f"  {component}: {len(used)}/{len(expected)} cocok, {len(found)} kandidat")
        for item in missed:
            print(f"    terlewat: {item}")
