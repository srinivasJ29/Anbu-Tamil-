"""
TamilVision AI - Phase 14: Multi-Page PDF & Document Layout Analysis Pipeline
Extracts, segments, recognizes, and translates multi-page scanned and born-digital Tamil PDFs.
"""

import io
import json
import logging
import os
import sys
import time
from typing import Any, Dict, List, Optional, Tuple, Union
import cv2
import fitz  # PyMuPDF
import numpy as np
from PIL import Image

project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from ml.ocr.dla.layout_analyzer import DocumentLayoutAnalyzer
from ml.pipeline.integrated_pipeline import TamilVisionPipeline

logger = logging.getLogger("TamilPDFPipeline")


class TamilPDFPipeline:
    """
    End-to-End Pipeline for Multi-Page Tamil PDF documents:
    PDF -> High-DPI Page Rendering -> Document Layout Analysis -> OCR -> Translation -> Structured Export.
    """

    def __init__(
        self,
        vision_pipeline: Optional[TamilVisionPipeline] = None,
        dpi: int = 150
    ):
        self.dpi = dpi
        self.dla = DocumentLayoutAnalyzer()
        if vision_pipeline is None:
            self.vision_pipeline = TamilVisionPipeline()
        else:
            self.vision_pipeline = vision_pipeline

    def render_pdf_pages(self, pdf_input: Union[str, bytes]) -> List[np.ndarray]:
        """
        Renders all pages of a PDF into high-resolution RGB numpy images using PyMuPDF (fitz).
        """
        if isinstance(pdf_input, str):
            doc = fitz.open(pdf_input)
        elif isinstance(pdf_input, bytes):
            doc = fitz.open(stream=pdf_input, filetype="pdf")
        else:
            raise TypeError("pdf_input must be a file path string or bytes")

        page_images = []
        zoom = self.dpi / 72.0  # 72 points per inch default
        matrix = fitz.Matrix(zoom, zoom)

        for page_idx in range(len(doc)):
            page = doc.load_page(page_idx)
            pix = page.get_pixmap(matrix=matrix, alpha=False)
            # Convert pixmap to numpy RGB array
            img_arr = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.height, pix.width, 3)
            # Convert RGB to BGR for OpenCV
            bgr = cv2.cvtColor(img_arr, cv2.COLOR_RGB2BGR)
            page_images.append(bgr)

        doc.close()
        return page_images

    def process_pdf(
        self,
        pdf_input: Union[str, bytes],
        max_pages: Optional[int] = None
    ) -> Dict[str, Any]:
        """
        Processes multi-page PDF document:
        Layout analysis, multi-column reading order, Tamil OCR, Thirukkural detection, and translation.
        """
        t0 = time.perf_counter()
        pages = self.render_pdf_pages(pdf_input)

        if max_pages and len(pages) > max_pages:
            pages = pages[:max_pages]

        page_results = []
        all_tamil_text = []
        all_english_text = []
        detected_kurals = []

        for p_idx, page_img in enumerate(pages, 1):
            t_page_start = time.perf_counter()

            # 1. Document Layout Analysis
            layout = self.dla.analyze_page(page_img)

            # 2. Process Blocks in Reading Order
            page_tamil_lines = []
            page_english_lines = []
            block_dicts = []

            for b in layout["blocks"]:
                # Crop block
                bx, by, bw, bh = b.bbox
                block_crop = page_img[by:by+bh, bx:bx+bw]

                # Run OCR on block
                ocr_res = self.vision_pipeline.extract_text_from_image(block_crop)
                block_tamil = ocr_res.get("extracted_tamil", "").strip()

                if block_tamil:
                    # Run translation and Thirukkural detection
                    pipe_res = self.vision_pipeline.process(tamil_text=block_tamil)
                    b.text = block_tamil
                    b.translated_text = pipe_res.get("translated_english", "")

                    if pipe_res.get("is_thirukkural") and pipe_res.get("thirukkural_metadata"):
                        detected_kurals.append({
                            "page": p_idx,
                            "kural": pipe_res["thirukkural_metadata"]
                        })

                    page_tamil_lines.append(b.text)
                    page_english_lines.append(b.translated_text)

                block_dicts.append(b.to_dict())

            # Fallback if no blocks were segmented
            if not page_tamil_lines:
                ocr_res = self.vision_pipeline.extract_text_from_image(page_img)
                full_tamil = ocr_res.get("extracted_tamil", "").strip()
                if full_tamil:
                    pipe_res = self.vision_pipeline.process(tamil_text=full_tamil)
                    page_tamil_lines.append(full_tamil)
                    page_english_lines.append(pipe_res.get("translated_english", ""))
                    if pipe_res.get("is_thirukkural") and pipe_res.get("thirukkural_metadata"):
                        detected_kurals.append({
                            "page": p_idx,
                            "kural": pipe_res["thirukkural_metadata"]
                        })

            p_tam_str = "\n\n".join(page_tamil_lines)
            p_eng_str = "\n\n".join(page_english_lines)

            all_tamil_text.append(f"--- [Page {p_idx}] ---\n" + p_tam_str)
            all_english_text.append(f"--- [Page {p_idx}] ---\n" + p_eng_str)

            page_dur_ms = round((time.perf_counter() - t_page_start) * 1000.0, 2)
            page_results.append({
                "page_number": p_idx,
                "width": layout["page_width"],
                "height": layout["page_height"],
                "is_multi_column": layout["is_multi_column"],
                "column_count": layout["column_count"],
                "block_count": layout["block_count"],
                "blocks": block_dicts,
                "extracted_tamil": p_tam_str,
                "translated_english": p_eng_str,
                "processing_ms": page_dur_ms
            })

        total_dur_ms = round((time.perf_counter() - t0) * 1000.0, 2)

        return {
            "page_count": len(pages),
            "pages": page_results,
            "full_extracted_tamil": "\n\n".join(all_tamil_text),
            "full_translated_english": "\n\n".join(all_english_text),
            "detected_thirukkurals": detected_kurals,
            "total_processing_ms": total_dur_ms,
            "average_ms_per_page": round(total_dur_ms / max(1, len(pages)), 2)
        }

    def generate_html_report(self, result: Dict[str, Any], document_name: str = "Tamil Document") -> str:
        """
        Generates a clean, downloadable bilingual HTML document report.
        """
        html = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <title>TamilVision AI - {document_name} Translation</title>
  <style>
    body {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; line-height: 1.6; max-width: 900px; margin: 30px auto; padding: 20px; color: #1e293b; }}
    h1 {{ color: #0284c7; border-bottom: 2px solid #e2e8f0; padding-bottom: 8px; }}
    .page-header {{ background: #0284c7; color: white; padding: 6px 14px; border-radius: 8px; font-weight: bold; font-size: 0.9rem; margin-top: 30px; }}
    .grid {{ display: grid; grid-template-columns: 1fr 1fr; gap: 20px; margin-top: 15px; }}
    .box {{ background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 12px; padding: 18px; }}
    .tamil {{ font-size: 1.05rem; white-space: pre-wrap; font-family: 'Noto Sans Tamil', serif; }}
    .english {{ font-size: 1.0rem; white-space: pre-wrap; }}
    .kural-card {{ background: #fffbeb; border: 1px solid #f59e0b; border-radius: 10px; padding: 14px; margin-top: 14px; }}
  </style>
</head>
<body>
  <h1>TamilVision AI – Document Translation Report</h1>
  <p><strong>Document:</strong> {document_name} | <strong>Pages:</strong> {result['page_count']} | <strong>Processing Time:</strong> {result['total_processing_ms']} ms</p>
"""
        for p in result["pages"]:
            html += f"""
  <div class="page-header">Page {p['page_number']} (Columns: {p['column_count']}, Blocks: {p['block_count']})</div>
  <div class="grid">
    <div class="box">
      <h4>Tamil (Recognized OCR)</h4>
      <div class="tamil">{p['extracted_tamil'] or 'No text detected.'}</div>
    </div>
    <div class="box">
      <h4>English (Translated)</h4>
      <div class="english">{p['translated_english'] or 'No translation.'}</div>
    </div>
  </div>
"""
        html += """
</body>
</html>"""
        return html
