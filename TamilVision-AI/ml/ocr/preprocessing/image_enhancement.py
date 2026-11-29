"""
Tamil Document Image Enhancement & Preprocessing Module
Includes deskewing, illumination normalization, shadow removal, and contrast enhancement.
"""

import cv2
import numpy as np


def deskew_image(image: np.ndarray) -> tuple[np.ndarray, float]:
    """
    Detects skew angle of document text using minimum bounding rectangle of text contours
    and rotates image to restore horizontal orientation.
    """
    if len(image.shape) == 3:
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    else:
        gray = image.copy()

    # Invert and binarize for contour detection
    _, thresh = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)

    # Find non-zero points (text pixels)
    coords = np.column_stack(np.where(thresh > 0))
    if len(coords) < 50:
        return image, 0.0

    # minAreaRect returns box points and angle
    angle = cv2.minAreaRect(coords)[-1]

    # Adjust angle convention from OpenCV
    if angle < -45:
        angle = -(90 + angle)
    elif angle > 45:
        angle = 90 - angle

    # Ignore micro-angles (< 0.2 degrees) to prevent interpolation blur
    if abs(angle) < 0.2:
        return image, 0.0

    (h, w) = image.shape[:2]
    center = (w // 2, h // 2)
    M = cv2.getRotationMatrix2D(center, angle, 1.0)
    rotated = cv2.warpAffine(
        image, M, (w, h),
        flags=cv2.INTER_CUBIC,
        borderMode=cv2.BORDER_REPLICATE
    )
    return rotated, float(angle)


def remove_shadows_and_normalize(image: np.ndarray) -> np.ndarray:
    """
    Removes non-uniform illumination, background shadows, and paper discoloration
    by estimating background illumination with morphological dilation.
    """
    if len(image.shape) == 3:
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    else:
        gray = image.copy()

    # Large structural kernel to estimate paper background illumination
    dilated_bg = cv2.dilate(gray, np.ones((11, 11), np.uint8))
    bg_blur = cv2.medianBlur(dilated_bg, 21)

    # Difference between background and image
    diff = 255 - cv2.absdiff(gray, bg_blur)

    # Normalize dynamic range
    norm = cv2.normalize(diff, None, alpha=0, beta=255, norm_type=cv2.NORM_MINMAX, dtype=cv2.CV_8U)
    return norm


def enhance_contrast_clahe(image: np.ndarray, clip_limit: float = 2.0, tile_size: tuple = (8, 8)) -> np.ndarray:
    """Applies Contrast Limited Adaptive Histogram Equalization."""
    if len(image.shape) == 3:
        lab = cv2.cvtColor(image, cv2.COLOR_BGR2LAB)
        l, a, b = cv2.split(lab)
        clahe = cv2.createCLAHE(clipLimit=clip_limit, tileGridSize=tile_size)
        cl = clahe.apply(l)
        limg = cv2.merge((cl, a, b))
        return cv2.cvtColor(limg, cv2.COLOR_LAB2BGR)
    else:
        clahe = cv2.createCLAHE(clipLimit=clip_limit, tileGridSize=tile_size)
        return clahe.apply(image)


def binarize_for_ocr(gray_image: np.ndarray) -> np.ndarray:
    """
    Robust adaptive binarization (Sauvola-inspired adaptive Gaussian thresholding)
    optimized for varying ink density in printed and handwritten Tamil scripts.
    """
    blurred = cv2.GaussianBlur(gray_image, (3, 3), 0)
    binary = cv2.adaptiveThreshold(
        blurred, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 25, 11
    )
    return binary


def preprocess_document_for_ocr(image_path_or_array) -> dict:
    """
    Full document enhancement pipeline:
    1. Read / convert to BGR/gray
    2. Deskew
    3. Illumination correction / shadow removal
    4. Contrast enhancement
    5. Clean grayscale & high-contrast binary
    """
    if isinstance(image_path_or_array, str):
        image = cv2.imread(image_path_or_array)
        if image is None:
            raise FileNotFoundError(f"Cannot load image: {image_path_or_array}")
    else:
        image = image_path_or_array.copy()

    # Step 1: Deskew
    deskewed, angle = deskew_image(image)

    # Step 2: Shadow removal and background normalization
    cleaned_gray = remove_shadows_and_normalize(deskewed)

    # Step 3: CLAHE contrast enhancement
    enhanced_gray = enhance_contrast_clahe(cleaned_gray)

    # Step 4: Adaptive binarization
    binary_mask = binarize_for_ocr(enhanced_gray)

    return {
        "original": image,
        "deskewed": deskewed,
        "skew_angle": angle,
        "enhanced_gray": enhanced_gray,
        "binary": binary_mask,
    }


def enhance_tamil_document(image: np.ndarray) -> np.ndarray:
    """Enhances document and returns cleaned grayscale / binary image."""
    res = preprocess_document_for_ocr(image)
    return res["enhanced_gray"]

