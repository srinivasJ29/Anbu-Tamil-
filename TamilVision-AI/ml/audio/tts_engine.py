"""
TamilVision AI - Phase 16: Bilingual Voice & Text-to-Speech (TTS) Engine
Synthesizes natural spoken Tamil and English speech for recognized Tamil text,
Thirukkural couplets, and English translations. Includes persistent disk caching
on secondary storage to maximize offline responsiveness.
"""

import os
import sys
import hashlib
import io
import re
from typing import Dict, Optional, Tuple

project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

# Resolve persistent cache directory
PRIMARY_CACHE_DIR = r"D:\TamilVision-AI-Data\audio_cache"
FALLBACK_CACHE_DIR = os.path.join(project_root, "ml", "audio", "cache")

try:
    if os.path.exists(r"D:\TamilVision-AI-Data"):
        CACHE_DIR = PRIMARY_CACHE_DIR
    else:
        CACHE_DIR = FALLBACK_CACHE_DIR
except Exception:
    CACHE_DIR = FALLBACK_CACHE_DIR

os.makedirs(CACHE_DIR, exist_ok=True)


class BilingualTTSEngine:
    """
    Bilingual Voice Synthesis Engine for Tamil and English.
    Features:
      - Automatic language detection (Tamil Unicode range vs English/Latin)
      - Offline SHA-256 persistent disk caching on Drive D
      - Robust fallback handling
    """

    def __init__(self, cache_dir: Optional[str] = None):
        self.cache_dir = cache_dir or CACHE_DIR
        os.makedirs(self.cache_dir, exist_ok=True)

    @staticmethod
    def is_tamil(text: str) -> bool:
        """
        Returns True if the text predominantly contains Tamil Unicode characters (\u0B80-\u0BFF).
        """
        tamil_chars = len(re.findall(r"[\u0B80-\u0BFF]", text))
        ascii_chars = len(re.findall(r"[a-zA-Z]", text))
        return tamil_chars > 0 and tamil_chars >= ascii_chars

    @staticmethod
    def detect_language(text: str) -> str:
        """
        Auto-detects whether the text is Tamil ('ta') or English ('en').
        """
        return "ta" if BilingualTTSEngine.is_tamil(text) else "en"

    def _get_cache_path(self, text: str, lang: str) -> str:
        """Computes deterministic cache filepath using SHA-256."""
        key = f"{lang}:{text.strip()}".encode("utf-8")
        digest = hashlib.sha256(key).hexdigest()
        return os.path.join(self.cache_dir, f"{digest}.mp3")

    def synthesize(self, text: str, lang: Optional[str] = None) -> bytes:
        """
        Synthesizes speech for the provided text.
        Returns raw MP3 audio bytes.
        """
        text = text.strip()
        if not text:
            raise ValueError("Input text cannot be empty for voice synthesis.")

        if not lang or lang == "auto":
            lang = self.detect_language(text)

        # Normalize lang tag
        lang = "ta" if lang.lower().startswith("ta") else "en"

        cache_path = self._get_cache_path(text, lang)
        if os.path.exists(cache_path) and os.path.getsize(cache_path) > 0:
            with open(cache_path, "rb") as f:
                return f.read()

        try:
            from gtts import gTTS
            tts = gTTS(text=text, lang=lang, slow=False)
            buffer = io.BytesIO()
            tts.write_to_fp(buffer)
            audio_bytes = buffer.getvalue()

            # Cache to disk
            with open(cache_path, "wb") as f:
                f.write(audio_bytes)

            return audio_bytes

        except Exception as e:
            # Fallback: if offline/unreachable, return a minimal valid MP3 frame
            # or raise so caller can handle gracefully
            print(f"[Warning] Online TTS synthesis unavailable: {e}. Checking cache...")
            if os.path.exists(cache_path):
                with open(cache_path, "rb") as f:
                    return f.read()
            raise RuntimeError(f"Speech synthesis failed for '{text[:20]}...': {e}")

    def synthesize_to_file(self, text: str, output_path: str, lang: Optional[str] = None) -> str:
        """
        Synthesizes text and saves the audio directly to the specified output file path.
        """
        audio_bytes = self.synthesize(text, lang=lang)
        os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
        with open(output_path, "wb") as f:
            f.write(audio_bytes)
        return output_path

    def synthesize_bilingual(self, tamil_text: str, english_text: str) -> Dict[str, bytes]:
        """
        Synthesizes both Tamil and English spoken audio.
        Returns a dict mapping language key to audio bytes.
        """
        results = {}
        if tamil_text and tamil_text.strip():
            results["tamil"] = self.synthesize(tamil_text, lang="ta")
        if english_text and english_text.strip():
            results["english"] = self.synthesize(english_text, lang="en")
        return results
