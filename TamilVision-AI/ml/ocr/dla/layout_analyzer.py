"""
TamilVision AI - Phase 14: Document Layout Analysis (DLA) & Reading Order Engine
Analyzes document pages, detects multi-column gutters, filters headers/footers,
and orders text blocks into natural topological reading order.
"""

from typing import Dict, List, Optional, Tuple
import cv2
import numpy as np


class LayoutBlock:
    def __init__(self, x: int, y: int, w: int, h: int, block_type: str = "paragraph", column_id: int = 0):
        self.x = x
        self.y = y
        self.w = w
        self.h = h
        self.block_type = block_type  # 'header', 'footer', 'heading', 'paragraph', 'couplet'
        self.column_id = column_id
        self.lines: List[Dict] = []
        self.text: str = ""
        self.translated_text: str = ""

    @property
    def bbox(self) -> Tuple[int, int, int, int]:
        return (self.x, self.y, self.w, self.h)

    def to_dict(self) -> Dict:
        return {
            "bbox": self.bbox,
            "block_type": self.block_type,
            "column_id": self.column_id,
            "text": self.text,
            "translated_text": self.translated_text,
            "line_count": len(self.lines)
        }


class DocumentLayoutAnalyzer:
    """
    Layout analyzer for single and multi-column Tamil documents, newspapers, and literary texts.
    """

    def __init__(
        self,
        header_ratio: float = 0.08,
        footer_ratio: float = 0.06,
        min_gutter_width: int = 25
    ):
        self.header_ratio = header_ratio
        self.footer_ratio = footer_ratio
        self.min_gutter_width = min_gutter_width

    def analyze_page(self, image: np.ndarray) -> Dict:
        """
        Analyzes a document page image:
        1. Identifies header and footer zones.
        2. Detects column gutters (1-column vs 2-column layout).
        3. Segments paragraphs and orders them in reading sequence.
        """
        if len(image.shape) == 3:
            gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        else:
            gray = image.copy()

        h, w = gray.shape[:2]

        # 1. Zone Boundaries
        header_y = int(h * self.header_ratio)
        footer_y = int(h * (1.0 - self.footer_ratio))
        body_gray = gray[header_y:footer_y, :]

        # 2. Binarize for layout structure
        _, thresh = cv2.threshold(body_gray, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)

        # 3. Detect Column Gutters via Vertical Projection Profile
        vert_proj = np.sum(thresh, axis=0)  # Shape: (w,)
        # Smooth projection
        kernel_smooth = np.ones(15) / 15.0
        smooth_proj = np.convolve(vert_proj, kernel_smooth, mode="same")

        # Find deep valleys (zero or very low ink columns in the central region)
        mid_start = int(w * 0.35)
        mid_end = int(w * 0.65)
        mid_slice = smooth_proj[mid_start:mid_end]

        is_multi_column = False
        columns = [(0, w)]  # Default 1 column

        if len(mid_slice) > 0 and np.min(mid_slice) < np.mean(smooth_proj) * 0.15:
            # Found significant central gutter
            valley_idx = mid_start + int(np.argmin(mid_slice))
            is_multi_column = True
            columns = [(0, valley_idx), (valley_idx, w)]

        # 4. Segment Blocks within Each Column
        blocks: List[LayoutBlock] = []

        for col_id, (col_x1, col_x2) in enumerate(columns):
            col_thresh = thresh[:, col_x1:col_x2]

            # Dilation to merge words into paragraphs
            kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (int(w * 0.03), 8))
            dilated = cv2.dilate(col_thresh, kernel, iterations=2)

            contours, _ = cv2.findContours(dilated, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            col_blocks = []

            for c in contours:
                bx, by, bw, bh = cv2.boundingRect(c)
                # Filter noise
                if bh < 12 or bw < 30:
                    continue

                abs_x = col_x1 + bx
                abs_y = header_y + by

                # Classify block type
                btype = "heading" if bh < 30 and bw < (col_x2 - col_x1) * 0.6 else "paragraph"
                col_blocks.append(LayoutBlock(abs_x, abs_y, bw, bh, block_type=btype, column_id=col_id))

            # Sort top-to-bottom within column
            col_blocks.sort(key=lambda b: b.y)
            blocks.extend(col_blocks)

        return {
            "page_width": w,
            "page_height": h,
            "is_multi_column": is_multi_column,
            "column_count": len(columns),
            "columns": columns,
            "header_zone": (0, 0, w, header_y),
            "footer_zone": (0, footer_y, w, h - footer_y),
            "blocks": blocks,
            "block_count": len(blocks)
        }
