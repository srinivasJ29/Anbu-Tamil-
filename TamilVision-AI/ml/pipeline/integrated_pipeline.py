"""
TamilVision AI - End-to-End Integrated OCR & Translation Pipeline
Unifies document image preprocessing, line segmentation, custom CRNN / neural OCR,
Unicode text reconstruction, Thirukkural literary intelligence lookup, and Tamil-to-English translation.
"""

import io
import json
import logging
import os
import sys
import time
from typing import Any, Dict, List, Optional, Union
import cv2
import numpy as np
from PIL import Image
import torch

project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from ml.ocr.detection.line_segmentation import HorizontalProjectionSegmenter
from ml.ocr.preprocessing.image_enhancement import enhance_tamil_document
from ml.ocr.recognition.crnn import TamilCRNN
from ml.ocr.recognition.vocab import TamilCanonicalVocab
from ml.translation.inference.translator import TamilToEnglishTranslator
from ml.translation.thirukkural_engine import ThirukkuralEngine

logger = logging.getLogger("TamilVisionPipeline")


class TamilVisionPipeline:
    """
    Production-ready end-to-end pipeline: Image -> Tamil OCR -> Thirukkural Check -> English Translation.
    """

    def __init__(
        self,
        crnn_checkpoint: Optional[str] = None,
        translation_checkpoint: Optional[str] = None,
        thirukkural_path: Optional[str] = None,
        device: str = "cpu"
    ):
        self.device = torch.device(device)

        # 1. Initialize Line Segmenter
        self.segmenter = HorizontalProjectionSegmenter(min_line_height=10, min_gap=3)

        # 2. Initialize Vocabulary and Custom CRNN
        self.vocab = TamilCanonicalVocab()
        if crnn_checkpoint is None:
            crnn_checkpoint = os.path.join(project_root, "ml", "checkpoints", "ocr", "best_crnn.pt")
            if not os.path.exists(crnn_checkpoint):
                crnn_checkpoint = "D:\\TamilVision-AI-Data\\checkpoints\\ocr\\best_crnn.pt"

        self.crnn_model = None
        if os.path.exists(crnn_checkpoint):
            try:
                self.crnn_model = TamilCRNN(num_classes=len(self.vocab), rnn_hidden_size=256)
                ckpt = torch.load(crnn_checkpoint, map_location=self.device)
                state = ckpt.get("model_state_dict", ckpt)
                self.crnn_model.load_state_dict(state)
                self.crnn_model.to(self.device)
                self.crnn_model.eval()
                logger.info("Loaded custom TamilCRNN checkpoint: %s", crnn_checkpoint)
            except Exception as e:
                logger.warning("Could not load CRNN checkpoint: %s", e)

        # 3. Neural Fallback OCR (lazy-loaded on demand from local weights on D: drive)
        self._neural_reader = None

        # 4. Initialize Thirukkural Intelligence Engine
        self.thirukkural_engine = None
        try:
            self.thirukkural_engine = ThirukkuralEngine(thirukkural_path)
            logger.info("Initialized Thirukkural Engine (1,330 couplets)")
        except Exception as e:
            logger.warning("Thirukkural Engine not loaded: %s", e)

        # 5. Initialize Translation Engine
        if translation_checkpoint is None:
            translation_checkpoint = os.path.join(project_root, "ml", "checkpoints", "translation", "best_seq2seq.pt")
            if not os.path.exists(translation_checkpoint):
                translation_checkpoint = "D:\\TamilVision-AI-Data\\checkpoints\\translation\\best_seq2seq.pt"

        src_tok = os.path.join(project_root, "ml", "checkpoints", "translation", "tamil_tokenizer.json")
        tgt_tok = os.path.join(project_root, "ml", "checkpoints", "translation", "english_tokenizer.json")

        self.translator = None
        if os.path.exists(translation_checkpoint) and os.path.exists(src_tok) and os.path.exists(tgt_tok):
            try:
                self.translator = TamilToEnglishTranslator(
                    model_path=translation_checkpoint,
                    src_tokenizer_path=src_tok,
                    tgt_tokenizer_path=tgt_tok,
                    device=device
                )
                logger.info("Loaded custom TamilToEnglishTranslator checkpoint")
            except Exception as e:
                logger.warning("Could not load TamilToEnglishTranslator: %s", e)

    @property
    def neural_reader(self):
        if self._neural_reader is None:
            easyocr_dir = r"D:\TamilVision-AI-Data\models\easyocr"
            if os.path.isdir(easyocr_dir):
                try:
                    import easyocr
                    self._neural_reader = easyocr.Reader(
                        ["ta", "en"],
                        gpu=False,
                        model_storage_directory=easyocr_dir,
                        download_enabled=False
                    )
                    logger.info("Loaded EasyOCR neural engine using local weights from %s", easyocr_dir)
                except Exception as e:
                    logger.warning("Could not initialize local EasyOCR: %s", e)
        return self._neural_reader

    def _load_image(self, image_input: Union[str, bytes, np.ndarray, Image.Image]) -> np.ndarray:
        """Standardizes all image input formats to a BGR numpy array."""
        if isinstance(image_input, str):
            img = cv2.imread(image_input)
            if img is None:
                raise ValueError(f"Failed to load image from path: {image_input}")
            return img
        elif isinstance(image_input, bytes):
            nparr = np.frombuffer(image_input, np.uint8)
            img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
            if img is None:
                raise ValueError("Failed to decode image bytes")
            return img
        elif isinstance(image_input, Image.Image):
            rgb = np.array(image_input)
            if len(rgb.shape) == 2:
                return cv2.cvtColor(rgb, cv2.COLOR_GRAY2BGR)
            return cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)
        elif isinstance(image_input, np.ndarray):
            if len(image_input.shape) == 2:
                return cv2.cvtColor(image_input, cv2.COLOR_GRAY2BGR)
            return image_input
        else:
            raise TypeError(f"Unsupported image input type: {type(image_input)}")

    def extract_text_from_image(self, image_input: Union[str, bytes, np.ndarray, Image.Image]) -> Dict[str, Any]:
        """
        Runs document enhancement, line segmentation, and multi-tier OCR.
        """
        t0 = time.perf_counter()
        img = self._load_image(image_input)

        # 1. Enhance image
        enhanced = enhance_tamil_document(img)

        # 2. Line segmentation
        line_crops, bboxes = self.segmenter.segment_lines(enhanced)

        # If image is already a single cropped line and segmenter returned 0 lines, use the whole image as 1 line
        if len(line_crops) == 0 and enhanced.shape[0] > 0 and enhanced.shape[1] > 0:
            line_crops = [enhanced]
            bboxes = [(0, enhanced.shape[0], 0, enhanced.shape[1])]

        line_results = []
        full_text_lines = []
        engine_used = "custom_crnn"

        # If custom CRNN model is loaded and lines found
        if self.crnn_model is not None and len(line_crops) > 0:
            for crop, bbox in zip(line_crops, bboxes):
                # Preprocess line crop for CRNN: (1, 1, 32, W)
                gray = cv2.cvtColor(crop, cv2.COLOR_BGR2GRAY) if len(crop.shape) == 3 else crop
                h, w = gray.shape
                target_w = max(32, int(w * (32.0 / max(1, h))))
                resized = cv2.resize(gray, (target_w, 32), interpolation=cv2.INTER_AREA)
                norm = resized.astype(np.float32) / 255.0
                tensor = torch.from_numpy(norm).unsqueeze(0).unsqueeze(0).to(self.device)

                with torch.no_grad():
                    logits = self.crnn_model(tensor)  # (T, 1, num_classes)
                    log_probs = torch.nn.functional.log_softmax(logits, dim=2)
                    preds = torch.argmax(log_probs, dim=2)  # (T, 1)
                    seq = preds.squeeze(1).tolist()
                    decoded_text = self.vocab.decode_ctc(seq)

                if decoded_text.strip():
                    line_results.append({
                        "bbox": bbox,
                        "text": decoded_text.strip(),
                        "engine": "custom_crnn"
                    })
                    full_text_lines.append(decoded_text.strip())

        # Neural fallback if CRNN returned sparse or no lines
        if (not full_text_lines or len(" ".join(full_text_lines)) < 4) and self.neural_reader is not None:
            engine_used = "easyocr_neural"
            line_results = []
            full_text_lines = []
            results = self.neural_reader.readtext(enhanced)
            for res in results:
                bbox_raw, text, conf = res
                if text.strip():
                    ymin = int(min(pt[1] for pt in bbox_raw))
                    ymax = int(max(pt[1] for pt in bbox_raw))
                    xmin = int(min(pt[0] for pt in bbox_raw))
                    xmax = int(max(pt[0] for pt in bbox_raw))
                    line_results.append({
                        "bbox": (ymin, ymax, xmin, xmax),
                        "text": text.strip(),
                        "confidence": round(float(conf), 3),
                        "engine": "easyocr_neural"
                    })
                    full_text_lines.append(text.strip())

        ocr_time = (time.perf_counter() - t0) * 1000.0
        combined_tamil_text = "\n".join(full_text_lines)

        return {
            "extracted_tamil": combined_tamil_text,
            "line_count": len(line_results),
            "lines": line_results,
            "ocr_engine": engine_used,
            "ocr_latency_ms": round(ocr_time, 2)
        }

    def process(self, image_input: Optional[Union[str, bytes, np.ndarray, Image.Image]] = None, tamil_text: Optional[str] = None) -> Dict[str, Any]:
        """
        Executes end-to-end:
        - Image OCR (if image provided) or direct text processing
        - Thirukkural Literary Intelligence Lookup
        - Neural/Custom Translation
        """
        t_start = time.perf_counter()
        ocr_details = {}

        if image_input is not None:
            ocr_res = self.extract_text_from_image(image_input)
            tamil_text = ocr_res["extracted_tamil"]
            ocr_details = ocr_res
        elif tamil_text is None:
            raise ValueError("Either image_input or tamil_text must be provided")

        tamil_text = (tamil_text or "").strip()

        # Step 2: Thirukkural Intelligence Matching
        is_kural = False
        kural_data = None
        english_translation = ""
        trans_engine = "custom_seq2seq"

        if self.thirukkural_engine and len(tamil_text) >= 8:
            matched_kural = self.thirukkural_engine.match_couplet(tamil_text, min_similarity=0.55)
            if matched_kural:
                is_kural = True
                kural_data = matched_kural
                english_translation = matched_kural["english_translation"]
                trans_engine = "thirukkural_literary_db"

        # Step 3: Custom / General Translation if not a Thirukkural
        t_trans_start = time.perf_counter()
        if not is_kural and tamil_text:
            if self.translator:
                # Translate per sentence/line
                lines = [ln.strip() for ln in tamil_text.split("\n") if ln.strip()]
                trans_lines = []
                for ln in lines:
                    trans_lines.append(self.translator.translate(ln))
                english_translation = "\n".join(trans_lines)
                trans_engine = "tamil_seq2seq_transformer"
            else:
                english_translation = "Translation model unavailable."
                trans_engine = "unavailable"

        trans_time = (time.perf_counter() - t_trans_start) * 1000.0
        total_time = (time.perf_counter() - t_start) * 1000.0

        return {
            "source_tamil": tamil_text,
            "translated_english": english_translation,
            "is_thirukkural": is_kural,
            "thirukkural_metadata": kural_data,
            "ocr_details": ocr_details,
            "pipeline_timing": {
                "ocr_ms": ocr_details.get("ocr_latency_ms", 0.0),
                "translation_ms": round(trans_time, 2),
                "total_ms": round(total_time, 2)
            },
            "engines_used": {
                "ocr": ocr_details.get("ocr_engine", "none"),
                "translation": trans_engine
            }
        }
