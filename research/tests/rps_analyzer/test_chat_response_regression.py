"""Mocked chat completion failure handling; no network or model calls."""
import json
import sys
from pathlib import Path
from unittest.mock import patch
from io import BytesIO

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
from rps_analyzer.model_adapter import ModelRuntimeError
from rps_analyzer.openai_compatible_adapter import OpenAICompatibleAdapter


def main():
    payload = {"item_id": "C1", "item_type": "cpmk", "original_text": "synthetic", "criteria": [], "context": {}}
    cases = [
        ({"choices": [{"message": {"content": ""}}]}, "empty content"),
        ({"choices": [{"message": {"content": "not json"}}]}, "not valid JSON"),
        ({"choices": [{"message": {"content": "{"}, "finish_reason": "length"}]}, "truncated"),
        ({"choices": [{"message": {"content": "[]"}}]}, "not a JSON object"),
        ({"choices": []}, "missing choice"),
        ({"error": {"message": "secret"}}, "endpoint returned an error"),
        ({"choices": [{"message": {"refusal": "secret"}}]}, "refused"),
    ]
    for response, expected in cases:
        adapter = OpenAICompatibleAdapter(base_url="https://example.invalid", model="mock", transport=lambda *args: response)
        try:
            adapter.generate_json("layer1_rubric", payload, config={"authorized": True})
        except ModelRuntimeError as error:
            assert expected in str(error), str(error)
            assert "secret" not in str(error)
        else:
            raise AssertionError(expected)
    adapter = OpenAICompatibleAdapter(base_url="https://example.invalid", model="mock")
    with patch("rps_analyzer.openai_compatible_adapter.urlopen", return_value=BytesIO(b"not json")):
        try:
            adapter.generate_json("layer1_rubric", payload, config={"authorized": True})
        except ModelRuntimeError as error:
            assert "HTTP body" in str(error)
        else:
            raise AssertionError("Invalid HTTP body accepted")
    response = {"choices": [{"message": {"content": json.dumps({"advice": "Check", "example": ""})}, "finish_reason": "stop"}]}
    adapter = OpenAICompatibleAdapter(base_url="https://example.invalid", model="mock", transport=lambda *args: response)
    assert adapter.generate_json("layer1_recommendation", {"item_type": "cpmk", "original_text": "synthetic", "findings": [1]}, config={"authorized": True})["advice"] == "Check"
    print("Mock chat response regression checks passed")


if __name__ == "__main__":
    main()
