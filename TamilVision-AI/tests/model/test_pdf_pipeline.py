"""
Unit Tests for TamilVision AI Phase 14: Multi-Page PDF & Document Layout Analysis Pipeline
Tests PDF rendering via PyMuPDF, column gutter detection, paragraph reading order, and report generation.
"""

import os
import sys
import unittest
import cv2
import fitz
import numpy as np

project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from ml.ocr.dla.layout_analyzer import DocumentLayoutAnalyzer
from ml.pipeline.pdf_pipeline import TamilPDFPipeline


class TestPDFPipeline(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.dla = DocumentLayoutAnalyzer()
        cls.pdf_pipe = TamilPDFPipeline()

        # Create a synthetic 2-page test PDF in memory
        cls.doc = fitz.open()
        # Page 1: Single column
        page1 = cls.doc.new_page(width=400, height=500)
        page1.insert_text((50, 80), "Hello Tamil World", fontsize=16)

        # Page 2: Two columns
        page2 = cls.doc.new_page(width=500, height=600)
        page2.insert_text((40, 100), "Column 1 text", fontsize=14)
        page2.insert_text((280, 100), "Column 2 text", fontsize=14)

        cls.pdf_bytes = cls.doc.tobytes()

    @classmethod
    def tearDownClass(cls):
        cls.doc.close()

    def test_render_pdf_pages(self):
        pages = self.pdf_pipe.render_pdf_pages(self.pdf_bytes)
        self.assertEqual(len(pages), 2)
        self.assertIsInstance(pages[0], np.ndarray)
        self.assertGreater(pages[0].shape[0], 100)
        self.assertGreater(pages[0].shape[1], 100)

    def test_single_column_layout_analysis(self):
        # Create 1-column image
        img = np.ones((600, 450, 3), dtype=np.uint8) * 255
        cv2.rectangle(img, (40, 100), (410, 180), (0, 0, 0), -1)  # Paragraph 1
        cv2.rectangle(img, (40, 220), (410, 300), (0, 0, 0), -1)  # Paragraph 2

        layout = self.dla.analyze_page(img)
        self.assertEqual(layout["column_count"], 1)
        self.assertFalse(layout["is_multi_column"])
        self.assertGreaterEqual(layout["block_count"], 1)

    def test_multi_column_gutter_detection(self):
        # Create 2-column image with prominent central gutter
        img = np.ones((700, 600, 3), dtype=np.uint8) * 255
        # Column 1
        cv2.rectangle(img, (40, 100), (260, 250), (0, 0, 0), -1)
        cv2.rectangle(img, (40, 290), (260, 450), (0, 0, 0), -1)
        # Gutter: 260 to 340 (80px white space)
        # Column 2
        cv2.rectangle(img, (340, 100), (560, 250), (0, 0, 0), -1)
        cv2.rectangle(img, (340, 290), (560, 450), (0, 0, 0), -1)

        layout = self.dla.analyze_page(img)
        self.assertTrue(layout["is_multi_column"])
        self.assertEqual(layout["column_count"], 2)

    def test_process_pdf_and_html_generation(self):
        res = self.pdf_pipe.process_pdf(self.pdf_bytes, max_pages=1)
        self.assertEqual(res["page_count"], 1)
        self.assertIn("pages", res)
        self.assertIn("total_processing_ms", res)

        html = self.pdf_pipe.generate_html_report(res, "Test Document")
        self.assertIn("TamilVision AI", html)
        self.assertIn("Page 1", html)


if __name__ == "__main__":
    unittest.main()
