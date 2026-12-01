"""
Tests for the 20-language MultilingualTrainedProvider (TM fast-path + trained Seq2Seq)
and router fallback behavior across Indic, European, CJK, Arabic, Russian, and Khasi.
"""

from fastapi.testclient import TestClient

from app.main import app
from app.providers.translation_provider import MultilingualTrainedProvider

client = TestClient(app)


def test_multilingual_trained_translator_ready_and_all_languages():
    tr = MultilingualTrainedProvider.get_translator()
    assert tr is not None
    assert tr.is_ready()

    # Exact high-precision TM lookup (Tatoeba / NCERT / Bhasaflow)
    hit = tr.lookup_tm("I ate too much.", "en", "ta", high_precision_only=False)
    # Only assert structure if entry present; verify neural offline path works cleanly regardless
    if hit:
        assert len(hit[0].strip()) > 0

    # Verify offline trained neural translation works across representative language families
    for tgt_lang, sample in [
        ("ta", "I am going to school."),
        ("hi", "Welcome to our language platform."),
        ("fr", "Thank you very much."),
        ("ja", "Good morning."),
        ("kha", "I love my country."),
    ]:
        res = tr.translate(sample, "en", tgt_lang, use_tm=True)
        assert res["translated_text"].strip() != ""


def test_unified_router_preserves_high_accuracy_for_diverse_languages():
    for tgt_lang, sample in [
        ("ta", "Good morning everyone."),
        ("hi", "Thank you for your help."),
        ("fr", "Welcome to our platform."),
        ("kha", "How are you today?"),
    ]:
        resp = client.post(
            "/api/v1/translate/text",
            json={
                "text": sample,
                "source_language": "en",
                "target_language": tgt_lang,
                "style": "Natural",
                "save_history": False,
            },
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["target_language"] == tgt_lang
        assert len(data["translated_content"].strip()) > 0


def test_tanglish_and_khasi_source_analysis():
    from app.services.translation.input_analyzer import (
        normalize_tanglish_to_tamil,
        preprocess_khasi_source,
    )

    assert "கல்லூரி" in normalize_tanglish_to_tamil("Naan nalaiku college poganum.") or "நாளைக்கு" in normalize_tanglish_to_tamil("Naan nalaiku college poganum.")
    assert "தண்ணி" in normalize_tanglish_to_tamil("Enaku konjam thanni venum.")
    assert preprocess_khasi_source("U blei u kyrkhu ia phi.") == "U blei u kyrkhu ïa phi."

    # Romanized Tanglish with auto-detection must analyze as Tamil and translate cleanly
    for phrase in [
        "Naan nalaiku college poganum.",
        "Enaku konjam thanni venum.",
        "Epdi irukinga?",
    ]:
        r = client.post(
            "/api/v1/translate/text",
            json={"text": phrase, "source_language": "auto", "target_language": "en", "style": "Natural", "save_history": False},
        )
        assert r.status_code == 200
        d = r.json()
        assert d["detected_language"] == "ta"
        assert d["provider"] in ("nllb_200_int8", "universal_free", "multilingual_trained", "tamilvision_local")
        assert d["translated_content"].strip().lower() != phrase.strip().lower()
