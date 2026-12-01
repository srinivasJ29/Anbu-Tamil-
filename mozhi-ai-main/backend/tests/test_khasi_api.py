"""
Non-destructive tests for Khasi (kha) language registration, Latin+diacritic
auto-detection, and trained model API endpoint.
"""

from fastapi.testclient import TestClient

from app.main import app
from app.services.translation.language_detector import detect_language_local

client = TestClient(app)


def test_khasi_listed_in_languages_endpoint():
    resp = client.get("/api/v1/languages")
    assert resp.status_code == 200
    langs = resp.json()["languages"]
    codes = {lang["code"] for lang in langs}
    assert "kha" in codes
    assert "ta" in codes
    assert "en" in codes


def test_khasi_language_detection_without_affecting_english_or_tanglish():
    # Authentic Khasi with diacritic ï
    res_kha = detect_language_local("Ka pyrthei ka long kaba bha ban ïa kynduh.")
    assert res_kha.detected_language == "kha"

    # Authentic Khasi without diacritics
    res_kha2 = detect_language_local("Phi long kumno? Nga don kam ha kane ka shnong.")
    assert res_kha2.detected_language == "kha"

    # Standard English must still detect as en
    res_en = detect_language_local("How are you doing today? The weather is nice.")
    assert res_en.detected_language == "en"

    # Tanglish must still detect as ta
    res_ta = detect_language_local("Naan nalaiku college poganum.")
    assert res_ta.detected_language == "ta"
    assert res_ta.is_tanglish is True


def test_khasi_translation_api_endpoints():
    # Direct trained Khasi endpoint
    r1 = client.post(
        "/api/v1/tamilvision/khasi/translate",
        json={"text": "Phi tip?", "source_language": "kha", "target_language": "en", "style": "Natural"},
    )
    assert r1.status_code == 200
    d1 = r1.json()
    assert d1["detected_language"] == "kha"
    assert d1["target_language"] == "en"
    assert len(d1["translated_content"]) > 0

    # Unified /api/v1/translate/text router with auto-detected Khasi
    r2 = client.post(
        "/api/v1/translate/text",
        json={"text": "Phi long kumno?", "source_language": "auto", "target_language": "en", "style": "Natural", "save_history": False},
    )
    assert r2.status_code == 200
    d2 = r2.json()
    assert d2["detected_language"] == "kha"
    assert d2["provider"] == "khasi_trained"
    assert len(d2["translated_content"]) > 0

    # English -> Khasi translation check
    r3 = client.post(
        "/api/v1/translate/text",
        json={"text": "Work from home:", "source_language": "en", "target_language": "kha", "style": "Natural", "save_history": False},
    )
    assert r3.status_code == 200
    d3 = r3.json()
    assert d3["target_language"] == "kha"
    assert d3["provider"] == "khasi_trained"
    assert "jingtrei" in d3["translated_content"].lower() or len(d3["translated_content"]) > 0

    # Everyday Khasi phrases with source_language="auto" -> "en" must NOT fall into passthrough
    for phrase in [
        "Nga kwah ban bam ja.",
        "Phi leit shano?",
        "Balei phi wan slem?",
        "U khynnah u pule kot.",
        "Sngewbha ai um ia nga.",
    ]:
        rx = client.post(
            "/api/v1/translate/text",
            json={"text": phrase, "source_language": "auto", "target_language": "en", "style": "Natural", "save_history": False},
        )
        assert rx.status_code == 200
        dx = rx.json()
        assert dx["detected_language"] == "kha", f"Expected kha for {phrase!r}, got {dx}"
        assert dx["provider"] == "khasi_trained"
        assert dx["translated_content"].strip().lower() != phrase.strip().lower()

    # Ensure dirty CSV quote artifacts never leak from TM on en->kha
    r4 = client.post(
        "/api/v1/translate/text",
        json={"text": "Where are you going?", "source_language": "en", "target_language": "kha", "style": "Natural", "save_history": False},
    )
    assert r4.status_code == 200
    assert '"""' not in r4.json()["translated_content"]


def test_same_language_passthrough_and_auto_english_safety():
    # English -> English must return input cleanly (never MyMemory error or Tamil Seq2Seq)
    r_en = client.post(
        "/api/v1/translate/text",
        json={"text": "Good morning everyone.", "source_language": "auto", "target_language": "en", "style": "Natural", "save_history": False},
    )
    assert r_en.status_code == 200
    d_en = r_en.json()
    assert d_en["detected_language"] == "en"
    assert d_en["provider"] == "passthrough"
    assert d_en["translated_content"] == "Good morning everyone."

    # Khasi -> Khasi must passthrough cleanly
    r_kha = client.post(
        "/api/v1/translate/text",
        json={"text": "Phi long kumno?", "source_language": "kha", "target_language": "kha", "style": "Natural", "save_history": False},
    )
    assert r_kha.status_code == 200
    assert r_kha.json()["provider"] == "passthrough"
    assert r_kha.json()["translated_content"] == "Phi long kumno?"



