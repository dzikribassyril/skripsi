"""Unit tests for local fine-tuned Bi-Encoder similarity and Layer 3 threshold helpers."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from rps_analyzer.layer3 import classify_similarity, filter_pairs_by_similarity, plan
from rps_analyzer.local_embedding_similarity import compare


def _sample_course(course_id: str, university: str, cpmk_text: str, sub_text: str):
    return {
        "mata_kuliah": [
            {
                "id": course_id,
                "nama": "Algoritma dan Pemrograman",
                "universitas": university,
                "cpmk": [
                    {
                        "id": "CPMK-1",
                        "teks": cpmk_text,
                        "sub_cpmk": [
                            {
                                "id": "SUB-1",
                                "teks": sub_text,
                                "materi": [],
                            }
                        ],
                    }
                ],
            }
        ]
    }


class TestLocalEmbeddingSimilarity(unittest.TestCase):
    def setUp(self):
        self.left = _sample_course(
            "MK-A",
            "Universitas A",
            "Mahasiswa mampu mengimplementasikan pewarisan dan polimorfisme",
            "Mampu menerapkan algoritma pengurutan Bubble Sort",
        )
        self.right = _sample_course(
            "MK-B",
            "Universitas B",
            "Mampu menerapkan konsep inheritance dan polymorphism",
            "Mampu memahami operasi baca dan tulis berkas teks",
        )

    def test_classify_similarity_thresholds(self):
        self.assertEqual(classify_similarity(0.80, setara_threshold=0.65, berkaitan_threshold=0.45), "SETARA")
        self.assertEqual(classify_similarity(0.55, setara_threshold=0.65, berkaitan_threshold=0.45), "BERKAITAN")
        self.assertEqual(classify_similarity(0.30, setara_threshold=0.65, berkaitan_threshold=0.45), "BERBEDA")
        with self.assertRaises(ValueError):
            classify_similarity(0.5, setara_threshold=0.4, berkaitan_threshold=0.6)

    def test_compare_with_stub_encoder_and_prefix(self):
        seen_inputs = []

        def fake_encoder(texts):
            seen_inputs.extend(texts)
            return [
                [1.0, 0.0],
                [1.0, 0.0],
                [1.0, 0.0],
                [0.2, 0.979795897],
            ]

        result = compare(
            self.left,
            self.right,
            model_path="stub-e5",
            query_prefix="query: ",
            setara_threshold=0.65,
            berkaitan_threshold=0.45,
            encoder=fake_encoder,
        )
        self.assertEqual(result["method"], "local_finetuned_bi_encoder")
        self.assertEqual(result["dimensions"], 2)
        self.assertTrue(all(t.startswith("query: ") for t in seen_inputs))
        self.assertEqual(len(result["pairs"]), 2)

        by_comp = {row["component"]: row for row in result["pairs"]}
        self.assertEqual(by_comp["cpmk"]["predicted_label"], "SETARA")
        self.assertAlmostEqual(by_comp["cpmk"]["cosine_similarity"], 1.0, places=4)
        self.assertEqual(by_comp["sub_cpmk"]["predicted_label"], "BERBEDA")
        self.assertAlmostEqual(by_comp["sub_cpmk"]["cosine_similarity"], 0.2, places=4)

        self.assertEqual(result["summary"]["cpmk"]["counts"]["SETARA"], 1)
        self.assertEqual(result["summary"]["sub_cpmk"]["counts"]["BERBEDA"], 1)

    def test_filter_pairs_by_similarity(self):
        preview = plan(self.left, self.right)
        sim_rows = [
            {"component": "cpmk", "left_id": "MK-A:CPMK-1", "right_id": "MK-B:CPMK-1", "cosine_similarity": 0.78},
            {"component": "sub_cpmk", "left_id": "MK-A:SUB-1", "right_id": "MK-B:SUB-1", "cosine_similarity": 0.25},
        ]
        filtered = filter_pairs_by_similarity(preview, sim_rows, min_score=0.45)
        self.assertEqual(filtered["kept_count"], 1)
        self.assertEqual(filtered["pruned_count"], 1)
        self.assertEqual(filtered["kept_pairs"][0]["component"], "cpmk")
        self.assertEqual(filtered["pruned_pairs"][0]["predicted_label"], "BERBEDA")

    def test_invalid_thresholds_or_encoder_output(self):
        with self.assertRaises(ValueError):
            compare(self.left, self.right, setara_threshold=0.3, berkaitan_threshold=0.5, encoder=lambda x: [[1.0]] * len(x))
        with self.assertRaises(RuntimeError):
            compare(self.left, self.right, encoder=lambda x: [])


if __name__ == "__main__":
    unittest.main()
