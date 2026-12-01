"""
Mozhi AI - Input Source Linguistic Analyzer & Preprocessor
Reads and analyzes user input prior to neural translation:
  1. Converts Romanized Tamil (Tanglish) into native Tamil script while preserving
     embedded English loanwords so NLLB-200 reads and translates colloquial Tanglish cleanly.
  2. Normalizes Khasi orthography (e.g., standalone 'ia' -> 'ïa', 'khasi' -> 'Khasi',
     curly quotes -> clean ASCII) so NLLB-600M Khasi reads every token accurately.
  3. Provides small domain disambiguation helpers for classical terms (e.g., செம்மொழி).
"""

import re
from typing import Dict

TANGLISH_LEXICON: Dict[str, str] = {
    "naan": "நான்",
    "naanga": "நாங்கள்",
    "nee": "நீ",
    "neenga": "நீங்கள்",
    "avan": "அவன்",
    "ava": "அவள்",
    "aval": "அவள்",
    "avar": "அவர்",
    "avanga": "அவர்கள்",
    "naam": "நாம்",
    "namma": "நம்ம",
    "en": "என்",
    "ennoda": "என்னோட",
    "enaku": "எனக்கு",
    "enakku": "எனக்கு",
    "unaku": "உனக்கு",
    "unakku": "உனக்கு",
    "ungaluku": "உங்களுக்கு",
    "ungalukku": "உங்களுக்கு",
    "nalaiku": "நாளைக்கு",
    "naalaiku": "நாளைக்கு",
    "nalai": "நாளை",
    "innaiku": "இன்னைக்கு",
    "inniku": "இன்னைக்கு",
    "indru": "இன்று",
    "nethu": "நேத்து",
    "ippo": "இப்போ",
    "ippothu": "இப்போது",
    "eppo": "எப்போ",
    "epdi": "எப்படி",
    "eppadi": "எப்படி",
    "enna": "என்ன",
    "enga": "எங்கே",
    "enge": "எங்கே",
    "yen": "ஏன்",
    "yaar": "யார்",
    "yaaru": "யாரு",
    "evlo": "எவ்வளவு",
    "irukinga": "இருக்கீங்க",
    "irukkeenga": "இருக்கீங்க",
    "iruken": "இருக்கேன்",
    "irukken": "இருக்கேன்",
    "iruka": "இருக்கா",
    "iruku": "இருக்கு",
    "irukku": "இருக்கு",
    "irundha": "இருந்தா",
    "poganum": "போகணும்",
    "ponum": "போகணும்",
    "poren": "போறேன்",
    "poringa": "போறீங்க",
    "poreenga": "போறீங்க",
    "ponga": "போங்க",
    "po": "போ",
    "varanum": "வரணும்",
    "varen": "வரேன்",
    "varanga": "வராங்க",
    "vaanga": "வாங்க",
    "vaa": "வா",
    "varum": "வரும்",
    "varuma": "வருமா",
    "venum": "வேணும்",
    "vendum": "வேண்டும்",
    "venaam": "வேண்டாம்",
    "vendaam": "வேண்டாம்",
    "sollunga": "சொல்லுங்க",
    "sollu": "சொல்லு",
    "theriyum": "தெரியும்",
    "theriyala": "தெரியல",
    "theriyadhu": "தெரியாது",
    "puriyuthu": "புரியுது",
    "puriyala": "புரியல",
    "pannunga": "பண்ணுங்க",
    "pannu": "பண்ணு",
    "panren": "பண்றேன்",
    "panra": "பண்ற",
    "panringa": "பண்றீங்க",
    "saaptingala": "சாப்பிட்டீங்களா",
    "saptingala": "சாப்பிட்டீங்களா",
    "saapten": "சாப்பிட்டேன்",
    "sapten": "சாப்பிட்டேன்",
    "saapda": "சாப்பிட",
    "vanakkam": "வணக்கம்",
    "nandri": "நன்றி",
    "romba": "ரொம்ப",
    "konjam": "கொஞ்சம்",
    "nalla": "நல்ல",
    "nallathu": "நல்லது",
    "nallaiku": "நாளைக்கு",
    "illai": "இல்லை",
    "illa": "இல்ல",
    "aama": "ஆமா",
    "aamaam": "ஆமாம்",
    "sari": "சரி",
    "seri": "சரி",
    "thanni": "தண்ணி",
    "veedu": "வீடு",
    "veetuku": "வீட்டுக்கு",
    "veetla": "வீட்ல",
    "oru": "ஒரு",
    "kalyanam": "கல்யாணம்",
    "kaasu": "காசு",
    "neram": "நேரம்",
    "peru": "பேரு",
    "peyar": "பெயர்",
    "mazhai": "மழை",
    "kudunga": "குடுங்க",
    "kudu": "குடு",
    "padikiren": "படிக்கிறேன்",
    "padikanum": "படிக்கணும்",
    "velai": "வேலை",
    "thambi": "தம்பி",
    "anna": "அண்ணா",
    "akka": "அக்கா",
    "amma": "அம்மா",
    "appa": "அப்பா",
    "nanba": "நண்பா",
    "machan": "மச்சான்",
    "innum": "இன்னும்",
    "mudiyum": "முடியும்",
    "mudiyala": "முடியல",
    "mudiyadhu": "முடியாது",
    "kandippa": "கண்டிப்பா",
    "seekiram": "சீக்கிரம்",
    "valakkam": "வழக்கம்",
    "sandhosham": "சந்தோஷம்",
}

_WORD_TOKEN_RE = re.compile(r"([A-Za-z]+|[^A-Za-z]+)")


def normalize_tanglish_to_tamil(text: str) -> str:
    """Converts recognized Romanized Tamil (Tanglish) tokens to native Tamil script
    while keeping English loanwords (e.g. 'college', 'office') intact for mixed-script NLLB."""
    if not text or not text.strip():
        return text
    parts = _WORD_TOKEN_RE.findall(text)
    out = []
    for tok in parts:
        if tok.isalpha():
            mapped = TANGLISH_LEXICON.get(tok.lower())
            out.append(mapped if mapped else tok)
        else:
            out.append(tok)
    return "".join(out)


def preprocess_khasi_source(text: str) -> str:
    """Normalizes ASCII/slang Khasi spelling variations into standard Khasi orthography
    before feeding NLLB-600M Khasi so every content word is analyzed accurately."""
    if not text or not text.strip():
        return text
    s = text.strip()
    s = s.replace("“", '"').replace("”", '"').replace("’", "'").replace("‘", "'")
    # Convert standalone 'ia' -> 'ïa', 'Ia' -> 'Ïa', 'iing' -> 'ïing' (standard Khasi orthography)
    s = re.sub(r"\bia\b", "ïa", s)
    s = re.sub(r"\bIa\b", "Ïa", s)
    s = re.sub(r"\biing\b", "ïing", s, flags=re.IGNORECASE)
    s = re.sub(r"\biarap\b", "ïarap", s, flags=re.IGNORECASE)
    s = re.sub(r"\bkhasi\b", "Khasi", s)
    return s


def preprocess_source_for_neural(text: str, source_language: str, is_tanglish: bool = False) -> str:
    """Preprocesses input source text cleanly based on analyzed language/script."""
    src = (source_language or "").lower()
    if src == "ta" and is_tanglish:
        return normalize_tanglish_to_tamil(text)
    if src == "kha":
        return preprocess_khasi_source(text)
    return text
