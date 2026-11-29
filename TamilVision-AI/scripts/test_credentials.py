import asyncio
import os
import sys

backend_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "mozhi-ai-main", "backend"))
tv_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if backend_dir not in sys.path:
    sys.path.insert(0, backend_dir)
if tv_dir not in sys.path:
    sys.path.insert(0, tv_dir)

from app.core.config import get_settings
from app.providers.translation_provider import TranslationRouter

async def test_creds():
    settings = get_settings()
    print("--- CREDENTIALS AUDIT ---")
    print(f"Gemini Configured: {bool(settings.GEMINI_API_KEY)}")
    print(f"OpenAI Configured: {bool(settings.OPENAI_API_KEY)}")
    print(f"Google Cloud Project: {bool(settings.GOOGLE_CLOUD_PROJECT_ID)}")
    print(f"IndicTrans2 URL: {bool(settings.INDICTRANS2_API_URL)}")
    print(f"Firebase Configured: {bool(settings.FIREBASE_PROJECT_ID)}")

    router = TranslationRouter()
    print("\nInitialized Translation Providers in priority order:")
    for p in router.providers:
        print(f"  - {p.name}")

    print("\nTesting text translation ('வணக்கம்' -> English)...")
    try:
        translated, detected, provider = await router.translate("வணக்கம்", "ta", "en")
        print(f"  [SUCCESS] Provider '{provider}' translated: '{translated}' (detected: {detected})")
    except Exception as e:
        print(f"  [EXTERNAL PROVIDER FAILED/OFFLINE]: {e}")

    print("\nTesting Zero-Credential / Air-Gapped Offline Mode:")
    from ml.pipeline.integrated_pipeline import TamilVisionPipeline
    pipe = TamilVisionPipeline()
    print("  1. Offline Thirukkural Intelligence: ")
    kural = pipe.thirukkural_engine.get_by_id(1)
    print(f"     Couplet #1: '{kural['line1']}' -> '{kural['english_translation']}'")
    
    print("  2. Offline Local Seq2Seq Transformer Translation:")
    if pipe.translator:
        offline_trans = pipe.translator.translate("வணக்கம்")
        print(f"     Local Seq2Seq translated 'வணக்கம்' -> '{offline_trans}'")
        
    print("  3. Offline 156-Class HWCR ResNet/ONNX Engine:")
    from app.api.v1.router import get_hwcr_engine
    hwcr_model, hwcr_vocab = get_hwcr_engine()
    print(f"     HWCR Model loaded: {hwcr_model is not None}, Vocab size: {len(hwcr_vocab.classes)}")
    
    print("  4. Offline Bilingual TTS Synthesis:")
    from app.api.v1.router import get_tts_engine
    tts = get_tts_engine()
    audio = tts.synthesize("வணக்கம்", lang="ta")
    print(f"     TTS generated {len(audio)} bytes offline.")

if __name__ == "__main__":
    asyncio.run(test_creds())
