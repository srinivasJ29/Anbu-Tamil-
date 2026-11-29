"""
TamilVision AI - Thirukkural Intelligence Module
Provides literary matching, retrieval, and contextual commentary for all 1,330 Thirukkural couplets.
Integrates G.U. Pope's English translation, Mu. Varadarajan commentary, and Solomon Pappaiah commentary.
"""

import json
import os
import re
import unicodedata
from typing import Any, Dict, List, Optional, Tuple


class ThirukkuralEngine:
    """
    Search, exact matching, and fuzzy literary retrieval across all 1,330 Thirukkural couplets.
    """

    def __init__(self, json_path: Optional[str] = None):
        if json_path is None:
            # Locate thirukkural.json relative to project root
            base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
            json_path = os.path.join(base_dir, "data", "raw", "translation", "thirukkural.json")
            if not os.path.exists(json_path):
                # Check secondary volume D:
                json_path = "D:\\TamilVision-AI-Data\\raw\\translation\\thirukkural.json"

        self.json_path = json_path
        self.kural_by_id: Dict[int, Dict[str, Any]] = {}
        self.normalized_index: Dict[str, int] = {}
        self.kurals: List[Dict[str, Any]] = []
        self._load_corpus()

    @staticmethod
    def normalize_tamil(text: str) -> str:
        """Strips punctuation, whitespace, and normalizes Unicode NFC."""
        if not text:
            return ""
        text = unicodedata.normalize("NFC", text)
        text = re.sub(r"[^\u0B80-\u0BFF]", "", text)
        return text

    def _load_corpus(self):
        if not os.path.exists(self.json_path):
            raise FileNotFoundError(f"Thirukkural corpus not found at {self.json_path}")

        with open(self.json_path, "r", encoding="utf-8") as f:
            data = json.load(f)

        raw_kurals = data.get("kural", []) if isinstance(data, dict) else data
        self.kurals = raw_kurals

        for item in raw_kurals:
            number = item.get("Number")
            if number is None:
                continue
            number = int(number)
            self.kural_by_id[number] = item

            # Combine line1 and line2 for normalized indexing
            full_tamil = f"{item.get('Line1', '')} {item.get('Line2', '')}"
            norm_key = self.normalize_tamil(full_tamil)
            if norm_key:
                self.normalized_index[norm_key] = number

    def get_by_id(self, kural_no: int) -> Optional[Dict[str, Any]]:
        """Retrieves couplet by its canonical index (1 to 1330)."""
        kural = self.kural_by_id.get(kural_no)
        if not kural:
            return None
        return self._format_kural_response(kural)

    def match_couplet(self, tamil_text: str, min_similarity: float = 0.55) -> Optional[Dict[str, Any]]:
        """
        Matches an OCR-extracted Tamil text string against all 1,330 couplets.
        Uses exact substring containment and character/token n-gram overlap.
        """
        norm_query = self.normalize_tamil(tamil_text)
        if not norm_query or len(norm_query) < 8:
            return None

        # 1. Exact match check
        if norm_query in self.normalized_index:
            kural_no = self.normalized_index[norm_query]
            result = self._format_kural_response(self.kural_by_id[kural_no])
            result["match_type"] = "exact"
            result["confidence"] = 1.0
            return result

        # 2. Substring containment check
        for norm_key, kural_no in self.normalized_index.items():
            if norm_query in norm_key or norm_key in norm_query:
                result = self._format_kural_response(self.kural_by_id[kural_no])
                result["match_type"] = "substring"
                result["confidence"] = 0.95
                return result

        # 3. Character n-gram fuzzy similarity (handles minor OCR character errors)
        q_ngrams = set(norm_query[i:i+3] for i in range(len(norm_query) - 2))
        if not q_ngrams:
            return None

        best_score = 0.0
        best_kural_no = None

        for norm_key, kural_no in self.normalized_index.items():
            key_ngrams = set(norm_key[i:i+3] for i in range(len(norm_key) - 2))
            if not key_ngrams:
                continue
            intersection = len(q_ngrams.intersection(key_ngrams))
            dice = (2.0 * intersection) / (len(q_ngrams) + len(key_ngrams))
            if dice > best_score:
                best_score = dice
                best_kural_no = kural_no

        if best_score >= min_similarity and best_kural_no:
            result = self._format_kural_response(self.kural_by_id[best_kural_no])
            result["match_type"] = "fuzzy_ngram"
            result["confidence"] = round(best_score, 3)
            return result

        return None

    def search(self, query: str, limit: int = 5) -> List[Dict[str, Any]]:
        """Searches couplets by Tamil keyword or English term."""
        norm_query = query.strip().lower()
        results = []

        for item in self.kurals:
            tamil_text = f"{item.get('Line1', '')} {item.get('Line2', '')}".lower()
            translation = item.get("Translation", "").lower()
            explanation = item.get("explanation", "").lower()

            if norm_query in tamil_text or norm_query in translation or norm_query in explanation:
                results.append(self._format_kural_response(item))
                if len(results) >= limit:
                    break

        return results

    def _format_kural_response(self, kural: Dict[str, Any]) -> Dict[str, Any]:
        """Structures uniform literary metadata."""
        return {
            "kural_no": int(kural.get("Number", 0)),
            "line1": kural.get("Line1", "").strip(),
            "line2": kural.get("Line2", "").strip(),
            "full_tamil": f"{kural.get('Line1', '').strip()} {kural.get('Line2', '').strip()}",
            "english_translation": kural.get("Translation", "").strip(),
            "section": {
                "tamil": kural.get("Section_Tamil", ""),
                "english": kural.get("Section_English", "")
            },
            "chapter": {
                "tamil": kural.get("Chapter_Tamil", ""),
                "english": kural.get("Chapter_English", "")
            },
            "commentaries": {
                "mu_varadarajan": kural.get("mv", ""),
                "solomon_pappaiah": kural.get("sp", ""),
                "kalaignar": kural.get("mk", ""),
                "general_explanation": kural.get("explanation", "")
            },
            "translator_attribution": "Rev. G. U. Pope (1886) with classical Tamil commentaries"
        }
