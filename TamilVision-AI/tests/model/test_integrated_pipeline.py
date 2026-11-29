"""
Unit Tests for TamilVision AI Integrated OCR & Translation Pipeline
Verifies Thirukkural Intelligence retrieval, end-to-end processing, and schema consistency.
"""

import os
import sys
import unittest
import numpy as np

project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from ml.translation.thirukkural_engine import ThirukkuralEngine
from ml.pipeline.integrated_pipeline import TamilVisionPipeline


class TestIntegratedPipeline(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.thirukkural_engine = ThirukkuralEngine()
        cls.pipeline = TamilVisionPipeline()

    def test_thirukkural_lookup_by_id(self):
        kural1 = self.thirukkural_engine.get_by_id(1)
        self.assertIsNotNone(kural1)
        self.assertEqual(kural1["kural_no"], 1)
        self.assertIn("அகர முதல", kural1["line1"])
        self.assertIn("letters", kural1["english_translation"].lower())
        self.assertIn("commentaries", kural1)

    def test_thirukkural_exact_and_fuzzy_match(self):
        # Exact couplet 1
        query = "அகர முதல எழுத்தெல்லாம் ஆதி பகவன் முதற்றே உலகு"
        match = self.thirukkural_engine.match_couplet(query)
        self.assertIsNotNone(match)
        self.assertEqual(match["kural_no"], 1)
        self.assertGreaterEqual(match["confidence"], 0.9)

        # Slight OCR corruption in query
        corrupt_query = "அகர முதல எழுத்தெல்லாம் ஆதி பகவன் முதற்றே உலகு."
        match_corrupt = self.thirukkural_engine.match_couplet(corrupt_query)
        self.assertIsNotNone(match_corrupt)
        self.assertEqual(match_corrupt["kural_no"], 1)

    def test_thirukkural_search(self):
        results = self.thirukkural_engine.search("அன்பு", limit=3)
        self.assertGreaterEqual(len(results), 1)

    def test_pipeline_text_processing_with_thirukkural(self):
        text = "அகர முதல எழுத்தெல்லாம் ஆதி பகவன் முதற்றே உலகு."
        result = self.pipeline.process(tamil_text=text)

        self.assertTrue(result["is_thirukkural"])
        self.assertIsNotNone(result["thirukkural_metadata"])
        self.assertEqual(result["thirukkural_metadata"]["kural_no"], 1)
        self.assertIn("letters", result["translated_english"].lower())
        self.assertEqual(result["engines_used"]["translation"], "thirukkural_literary_db")
        self.assertIn("pipeline_timing", result)

    def test_pipeline_text_processing_general(self):
        text = "வணக்கம், இது ஒரு தமிழ் சோதனை."
        result = self.pipeline.process(tamil_text=text)

        self.assertFalse(result["is_thirukkural"])
        self.assertIsNone(result["thirukkural_metadata"])
        self.assertTrue(len(result["translated_english"]) > 0)
        self.assertIn("pipeline_timing", result)

    def test_pipeline_synthetic_image(self):
        # Synthetic white image with black text line area
        img = np.ones((100, 300, 3), dtype=np.uint8) * 255
        img[40:60, 20:280] = 0  # mock text band
        res = self.pipeline.extract_text_from_image(img)
        self.assertIn("extracted_tamil", res)
        self.assertIn("ocr_engine", res)
        self.assertIn("ocr_latency_ms", res)


if __name__ == "__main__":
    unittest.main()
