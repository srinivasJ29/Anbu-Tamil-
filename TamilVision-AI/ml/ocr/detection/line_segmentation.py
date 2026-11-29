"""
Document Layout Analysis & Text Line Segmentation Module
Extracts ordered text lines from processed document images using Horizontal Projection Profiles (HPP)
and morphological contour analysis.
"""

import cv2
import numpy as np


def segment_text_lines(
    binary_image: np.ndarray,
    min_line_height: int = 12,
    min_line_width: int = 40,
    padding: int = 4,
) -> list[dict]:
    """
    Segments a binarized document page into individual text-line image crops.
    Returns ordered list of dicts:
      [{"bbox": (x, y, w, h), "line_index": int, "line_crop": np.ndarray}]
    """
    h_doc, w_doc = binary_image.shape[:2]

    # Invert binary: text should be 1 (white), background 0 (black)
    if np.mean(binary_image) > 127:
        inv = cv2.bitwise_not(binary_image)
    else:
        inv = binary_image.copy()

    # Horizontal dilation to merge letters within the same line into a unified band
    kernel_len = max(int(w_doc * 0.02), 15)
    horiz_kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (kernel_len, 1))
    dilated_lines = cv2.dilate(inv, horiz_kernel, iterations=2)

    # Horizontal projection profile: sum pixel values along each row
    proj_profile = np.sum(dilated_lines, axis=1)

    # Threshold for text presence
    threshold = np.max(proj_profile) * 0.05
    in_line = False
    start_y = 0
    line_slices = []

    for y, val in enumerate(proj_profile):
        if val > threshold and not in_line:
            in_line = True
            start_y = y
        elif val <= threshold and in_line:
            in_line = False
            line_height = y - start_y
            if line_height >= min_line_height:
                line_slices.append((start_y, y))

    if in_line and (h_doc - start_y) >= min_line_height:
        line_slices.append((start_y, h_doc))

    # Fallback to connected component contour detection if HPP finds very few lines
    if len(line_slices) <= 1:
        contours, _ = cv2.findContours(dilated_lines, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        boxes = []
        for c in contours:
            x, y, w, h = cv2.boundingRect(c)
            if h >= min_line_height and w >= min_line_width:
                boxes.append((x, y, w, h))
        # Sort top-to-bottom
        boxes = sorted(boxes, key=lambda b: b[1])
        results = []
        for idx, (x, y, w, h) in enumerate(boxes, 1):
            y1 = max(0, y - padding)
            y2 = min(h_doc, y + h + padding)
            x1 = max(0, x - padding)
            x2 = min(w_doc, x + w + padding)
            crop = binary_image[y1:y2, x1:x2]
            results.append({
                "line_index": idx,
                "bbox": (x1, y1, x2 - x1, y2 - y1),
                "line_crop": crop,
            })
        return results

    # Construct crops from projection slices
    results = []
    for idx, (y1, y2) in enumerate(line_slices, 1):
        # Find horizontal bounds within this vertical slice
        slice_mask = inv[y1:y2, :]
        col_proj = np.sum(slice_mask, axis=0)
        col_indices = np.where(col_proj > 0)[0]
        if len(col_indices) == 0:
            continue
        x1 = max(0, int(col_indices[0]) - padding)
        x2 = min(w_doc, int(col_indices[-1]) + padding)

        if (x2 - x1) < min_line_width:
            continue

        y1_pad = max(0, y1 - padding)
        y2_pad = min(h_doc, y2 + padding)
        crop = binary_image[y1_pad:y2_pad, x1:x2]

        results.append({
            "line_index": idx,
            "bbox": (x1, y1_pad, x2 - x1, y2_pad - y1_pad),
            "line_crop": crop,
        })

    return results


class HorizontalProjectionSegmenter:
    """Class wrapper for text line segmentation."""

    def __init__(self, min_line_height: int = 12, min_line_width: int = 40, padding: int = 4, min_gap: int = 3):
        self.min_line_height = min_line_height
        self.min_line_width = min_line_width
        self.padding = padding
        self.min_gap = min_gap

    def segment_lines(self, image: np.ndarray) -> tuple[list[np.ndarray], list[tuple]]:
        """Segments lines and returns (list_of_crops, list_of_bboxes)."""
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY) if len(image.shape) == 3 else image
        segments = segment_text_lines(
            gray,
            min_line_height=self.min_line_height,
            min_line_width=self.min_line_width,
            padding=self.padding
        )
        crops = [s["line_crop"] for s in segments]
        bboxes = [s["bbox"] for s in segments]
        return crops, bboxes

