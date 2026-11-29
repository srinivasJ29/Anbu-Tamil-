"""
Unit tests for TamilVision AI Phase 16: Bilingual Voice / TTS Engine.
Tests language detection, caching, and MP3 audio stream generation.
"""

import os
import sys
import pytest

project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from ml.audio.tts_engine import BilingualTTSEngine


def test_language_detection():
    """Verify Tamil and English text language detection."""
    engine = BilingualTTSEngine()
    assert engine.detect_language("அகர முதல எழுத்தெல்லாம்") == "ta"
    assert engine.detect_language("வணக்கம்") == "ta"
    assert engine.detect_language("Hello world, this is English") == "en"
    assert engine.detect_language("'A' leads letters; the Ancient Lord") == "en"


def test_tamil_character_detection():
    """Verify is_tamil correctly identifies Tamil Unicode codepoints."""
    assert BilingualTTSEngine.is_tamil("குறள்") is True
    assert BilingualTTSEngine.is_tamil("Thirukkural") is False


def test_tts_synthesis_tamil(tmp_path):
    """Verify Tamil speech synthesis produces valid MP3 bytes and caches them."""
    engine = BilingualTTSEngine(cache_dir=str(tmp_path))
    tamil_phrase = "அகர முதல எழுத்தெல்லாம் ஆதி பகவன் முதற்றே உலகு."
    audio_bytes = engine.synthesize(tamil_phrase, lang="ta")

    assert isinstance(audio_bytes, bytes)
    assert len(audio_bytes) > 500  # MP3 frame size threshold

    # Verify cache hit
    cache_path = engine._get_cache_path(tamil_phrase, "ta")
    assert os.path.exists(cache_path)
    assert os.path.getsize(cache_path) == len(audio_bytes)

    # Second synthesis should be instantaneous from cache
    cached_bytes = engine.synthesize(tamil_phrase, lang="ta")
    assert cached_bytes == audio_bytes


def test_tts_synthesis_english(tmp_path):
    """Verify English speech synthesis produces valid MP3 bytes."""
    engine = BilingualTTSEngine(cache_dir=str(tmp_path))
    english_phrase = "'A' leads letters; the Ancient Lord Leads and lords the entire world"
    audio_bytes = engine.synthesize(english_phrase, lang="en")

    assert isinstance(audio_bytes, bytes)
    assert len(audio_bytes) > 500


def test_synthesize_bilingual(tmp_path):
    """Verify simultaneous bilingual synthesis."""
    engine = BilingualTTSEngine(cache_dir=str(tmp_path))
    results = engine.synthesize_bilingual(
        tamil_text="வணக்கம்",
        english_text="Welcome"
    )
    assert "tamil" in results
    assert "english" in results
    assert len(results["tamil"]) > 200
    assert len(results["english"]) > 200
