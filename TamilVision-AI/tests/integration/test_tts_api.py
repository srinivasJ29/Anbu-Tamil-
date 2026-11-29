"""
Integration test for TamilVision AI Phase 16: Live TTS REST Endpoints.
Verifies GET/POST /api/v1/tamilvision/tts and POST /api/v1/tamilvision/tts/bilingual.
"""

import pytest
import requests

BASE_URL = "http://127.0.0.1:8000/api/v1/tamilvision"


def test_live_tts_stream():
    """Verify live GET /tamilvision/tts returns streaming MP3 audio with 200 OK."""
    url = f"{BASE_URL}/tts"
    params = {"text": "வணக்கம் வாழ்க வளமுடன்", "lang": "ta"}
    resp = requests.get(url, params=params, timeout=10)
    assert resp.status_code == 200
    assert resp.headers.get("content-type") == "audio/mpeg"
    assert len(resp.content) > 500


def test_live_tts_bilingual_api():
    """Verify POST /tamilvision/tts/bilingual returns base64 data URLs."""
    url = f"{BASE_URL}/tts/bilingual"
    payload = {
        "tamil_text": "அகர முதல எழுத்தெல்லாம்",
        "english_text": "'A' leads letters; the Ancient Lord"
    }
    resp = requests.post(url, json=payload, timeout=10)
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "success"
    assert "tamil_audio_base64" in data
    assert data["tamil_audio_base64"].startswith("data:audio/mp3;base64,")
    assert "english_audio_base64" in data
    assert data["english_audio_base64"].startswith("data:audio/mp3;base64,")
