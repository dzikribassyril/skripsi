"""Qwen adapter contract checks; no model import, download, or inference."""

import sys
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from rps_analyzer.model_adapter import QwenAdapter
from rps_analyzer.openai_compatible_adapter import OpenAICompatibleAdapter


def main() -> None:
    adapter = QwenAdapter()
    payload = {"item_id": "C1", "item_type": "cpmk", "original_text": "teks", "criteria": [{"id": "LO01", "descriptors": {"0": "lemah", "1": "parsial", "2": "jelas"}}], "context": {}}
    try:
        adapter.generate_json("layer1_rubric", payload)
    except PermissionError:
        pass
    else:
        raise AssertionError("Inference must require explicit authorization")

    try:
        adapter.generate_json("unknown", payload, config={"authorized": True})
    except ValueError as error:
        assert "unsupported" in str(error)
    else:
        raise AssertionError("Unsupported task must be rejected")
    calls = []
    def mock_transport(url, body, api_key, timeout):
        calls.append((url, body, api_key, timeout))
        return {"choices": [{"message": {"content": '{"item_id":"C1","criteria":[]}'}}]}

    api = OpenAICompatibleAdapter(base_url="https://example.invalid/v1", api_key="test-secret", model="test-model", transport=mock_transport)
    try:
        api.generate_json("layer1_rubric", payload)
    except PermissionError:
        pass
    else:
        raise AssertionError("API request must require explicit authorization")
    result = api.generate_json("layer1_rubric", payload, config={"authorized": True})
    assert result == {"item_id": "C1", "criteria": []}
    assert calls[0][0] == "https://example.invalid/v1/chat/completions"
    assert calls[0][2] == "test-secret"
    assert calls[0][1]["response_format"] == {"type": "json_object"}
    assert calls[0][1]["messages"][1]["content"].find("lemah") >= 0
    narrative_response = {"choices": [{"message": {"content": json.dumps({"summary": "Cakupan terbatas.", "strengths": "", "improvements": "Belum dapat dinilai.", "recommended_actions": ""})}}]}
    narrative_calls = []
    def narrative_transport(url, body, api_key, timeout):
        narrative_calls.append(body)
        return narrative_response
    summary_api = OpenAICompatibleAdapter(base_url="https://example.invalid/v1", model="test-model", transport=narrative_transport)
    try:
        summary_api.generate_json("layer1_summary", {"summary": {}, "findings": []})
    except PermissionError:
        pass
    else:
        raise AssertionError("Narrative API call must require explicit authorization")
    narrative = summary_api.generate_json("layer1_summary", {"summary": {}, "findings": []}, config={"authorized": True})
    assert narrative["summary"] == "Cakupan terbatas."
    assert "Do not reassess" in narrative_calls[0]["messages"][0]["content"]
    assert "recommended_actions" in narrative_calls[0]["messages"][0]["content"]
    print("Adapter authorization, task and narrative checks passed; mocked transport only")


if __name__ == "__main__":
    main()
