import json
import os
import unittest
from unittest.mock import patch

from rps_analyzer.openai_compatible_adapter import OpenAICompatibleAdapter


class ComponentSuggestionTests(unittest.TestCase):
    def test_consent_and_prompt(self):
        calls = []
        def transport(url, body, key, timeout):
            calls.append(body)
            return {"choices": [{"message": {"content": json.dumps({"advice": "Periksa konteks.", "example": ""})}}]}
        adapter = OpenAICompatibleAdapter(base_url="https://example.test", model="mock", transport=transport)
        payload = {"item_type": "cpmk", "original_text": "Teks", "findings": [{"status": "NE"}]}
        with self.assertRaises(PermissionError):
            adapter.generate_json("layer1_recommendation", payload)
        self.assertFalse(calls)
        self.assertEqual(adapter.generate_json("layer1_recommendation", payload, config={"authorized": True})["example"], "")
        self.assertIn("NE berarti konteks belum cukup", calls[0]["messages"][0]["content"])

    def test_ui_excludes_error_and_requires_consent(self):
        from streamlit.testing.v1 import AppTest
        from pathlib import Path
        dashboard = Path(__file__).resolve().parents[2] / "src" / "rps_analyzer" / "dashboard.py"
        source = dashboard.read_text(encoding="utf-8")
        import ast
        tree = ast.parse(source)
        function = next(node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == "_render_component_recommendation")
        extracted = ast.get_source_segment(source, function)
        script = 'import os\nfrom typing import Any\nfrom urllib.parse import urlsplit\nimport streamlit as st\n' + extracted + '''\nclass Adapter:
    def __init__(self, **kwargs): pass
    def generate_json(self, task, payload, config):
        assert config['authorized'] is True
        assert len(payload['findings']) == 1 and payload['findings'][0]['status'] == 'NE'
        return {'advice': 'Periksa konteks.', 'example': ''}
OpenAICompatibleAdapter = Adapter
_render_component_recommendation({'run_id':'run'}, 'cpmk', 'item', 'teks', [
 {'status':'NE','criterion_id':'LO01','score':None,'reason':'konteks','evidence':[]},
 {'status':'ERROR','criterion_id':'LO02','score':None,'reason':'error','evidence':[]}])
'''
        with patch.dict(os.environ, {"OPENAI_BASE_URL": "https://example.test", "OPENAI_MODEL": "mock"}):
            app = AppTest.from_string(script).run()
            self.assertTrue(app.button[0].disabled)
            app.checkbox[0].check().run()
            self.assertFalse(app.button[0].disabled)
            app.button[0].click().run()
            self.assertFalse(app.exception)
            self.assertTrue(any("Periksa konteks." in item.value for item in app.markdown))


if __name__ == '__main__':
    unittest.main()
