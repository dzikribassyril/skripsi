"""Layer 3 planning, evidence validation and persistence tests (fake adapter only)."""
import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from rps_analyzer.layer3 import plan, validate_pair, validate_coverage
from rps_analyzer.layer3_store import Layer3Store
from rps_analyzer.storage import SnapshotStore

class FakeAdapter:
    model = "software-test-stub"
    calls = 0
    def generate_json(self, task, payload, config=None):
        assert config["authorized"] is True
        self.calls += 1
        if task == "layer3_pair":
            return {"left_id":payload["left_id"],"right_id":payload["right_id"],"component":payload["component"],"label":"BERKAITAN","reason":"Stub test only.","evidence":[{"item_id":payload["left_id"],"quote":payload["left_text"][:8]},{"item_id":payload["right_id"],"quote":payload["right_text"][:8]}]}
        target=payload["target_text"]
        return {"target_id":payload["target_id"],"label":"FULL","supporting_ids":[x["id"] for x in payload["candidates"]],"covered_aspects":[{"target_quote":target[:8],"reference_ids":[x["id"] for x in payload["candidates"]]}],"missing_aspects":[],"reason":"Stub test only."}

def main():
    fixture=json.loads((ROOT/"data"/"fixtures"/"rps-perancangan-basis-data.json").read_text(encoding="utf-8"))
    other=json.loads((ROOT/"data"/"fixtures"/"rps-perancangan-basis-data.json").read_text(encoding="utf-8"))
    a=fixture["mata_kuliah"][0]; b=other["mata_kuliah"][0]
    b["id"]="other-course"; b["nama"]="Database Systems"; b["universitas"]="Universitas Contoh"
    for i,c in enumerate(b["cpmk"]):
        c["id"]=f"B-C{i}"
        for j,s in enumerate(c["sub_cpmk"]):
            s["id"]=f"B-C{i}-S{j}"
    preview=plan(fixture,other)
    assert preview["total_pairs"]==sum(preview["pair_counts"].values())
    assert preview["pair_counts"]["cpmk"]==len(preview["items_a"]["cpmk"])*len(preview["items_b"]["cpmk"])
    try: plan(fixture,fixture)
    except ValueError: pass
    else: raise AssertionError("same university must be rejected")
    pair={"kind":"pair",**preview["pairs"][0]}
    good={"left_id":pair["left_id"],"right_id":pair["right_id"],"component":pair["component"],"label":"BERKAITAN","reason":"Valid evidence.","evidence":[{"item_id":pair["left_id"],"quote":pair["left_text"][:6]},{"item_id":pair["right_id"],"quote":pair["right_text"][:6]}]}
    assert validate_pair(pair,good)==good
    bad={**good,"evidence":[{"item_id":"fake","quote":"fake"}]}
    try: validate_pair(pair,bad)
    except ValueError: pass
    else: raise AssertionError("bad evidence must be rejected")
    coverage_task={"kind":"coverage","target_id":"A1","target_text":"Merancang basis data relasional","candidates":[{"id":"B1","text":"Merancang model basis data"}]}
    coverage={"target_id":"A1","label":"FULL","supporting_ids":["B1"],"covered_aspects":[{"target_quote":"Merancang basis data","reference_ids":["B1"]}],"missing_aspects":[],"reason":"Valid coverage."}
    assert validate_coverage(coverage_task,coverage)==coverage
    with tempfile.TemporaryDirectory() as directory:
        db=Path(directory)/"l3.sqlite"
        store=SnapshotStore(db); left_id=store.save(fixture); right_id=store.save(other)
        l3=Layer3Store(db); adapter=FakeAdapter()
        try: l3.execute(left_id,right_id,adapter)
        except PermissionError: pass
        else: raise AssertionError("explicit consent required")
        run_id=l3.execute(left_id,right_id,adapter,authorized=True)
        result=l3.latest(left_id,right_id)
        assert result["run_id"]==run_id and result["status"]=="SUCCEEDED"
        assert len(result["pairs"])==preview["total_pairs"]
        assert len(result["coverage"])==sum(len(preview["items_a"][c])+len(preview["items_b"][c]) for c in preview["items_a"])
        assert result["summary"]["max_calls_including_retries"] >= adapter.calls
        del result,l3,store
    print("Layer 3 plan, pair/coverage evidence, consent, persistence, directional records passed; fake adapter only")

if __name__=="__main__": main()
