"""
TamilVision AI - 20-Language Evaluation & Benchmark Script
Evaluates the trained Joint Multilingual Seq2Seq model (best_multilingual_seq2seq.pt)
and the full hybrid neural stack (NLLB-200 CT2 INT8 + Khasi CT2 INT8) across held-out
unseen test splits for ALL 19 non-English languages (<-> en, covering all 20 languages).
"""

from datetime import datetime
import json
import os
import sys
import time
from typing import Dict, List

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BACKEND_ROOT = os.path.join(os.path.dirname(PROJECT_ROOT), "mozhi-ai-main", "backend")
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)
if BACKEND_ROOT not in sys.path:
    sys.path.insert(0, BACKEND_ROOT)

from ml.translation.evaluation.metrics import TranslationEvaluator
from ml.translation.inference.multilingual_translator import MultilingualTranslator
from app.providers.nllb_provider import NLLBLocalProvider
from app.providers.translation_provider import KhasiTrainedProvider

MULTI_PROCESSED_DIR = r"D:\TamilVision-AI-Data\multilingual\processed"
BENCHMARK_JSON = os.path.join(PROJECT_ROOT, "ml", "experiments", "multilingual_evaluation_benchmark.json")
EVAL_MD = os.path.join(PROJECT_ROOT, "docs", "MULTILINGUAL_EVALUATION_REPORT.md")

LANGS = [
    "ta", "hi", "te", "ml", "kn", "bn", "mr", "gu", "pa", "ur",
    "fr", "de", "es", "ar", "ja", "ko", "zh", "ru", "kha",
]


def load_test_samples(lang: str, limit: int = 12) -> List[Dict]:
    path = os.path.join(MULTI_PROCESSED_DIR, lang, "test.jsonl")
    out: List[Dict] = []
    if not os.path.exists(path):
        return out
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            if line.strip():
                out.append(json.loads(line))
            if len(out) >= limit:
                break
    return out


def main():
    print("=" * 72)
    print("TamilVision AI - All 20 Languages Held-Out Evaluation Benchmark")
    print("=" * 72)

    multi_engine = MultilingualTranslator()
    multi_engine._ensure_neural()
    NLLBLocalProvider._ensure_loaded()
    khasi_tr = KhasiTrainedProvider.get_translator()

    per_lang_results: Dict[str, Dict] = {}
    all_trained_hyps: List[str] = []
    all_hybrid_hyps: List[str] = []
    all_refs: List[str] = []
    all_trained_lat: List[float] = []
    all_hybrid_lat: List[float] = []

    for lang in LANGS:
        samples = load_test_samples(lang, limit=6)
        if not samples:
            continue
        t_hyps, h_hyps, refs, t_lats, h_lats = [], [], [], [], []
        for s in samples:
            # Test both lang -> en and en -> lang on held-out unseen sentences
            pairs = [(s["tgt"], s["en"], lang, "en"), (s["en"], s["tgt"], "en", lang)]
            for src_txt, ref_txt, src_l, tgt_l in pairs:
                t0 = time.perf_counter()
                res_m = multi_engine.translate(src_txt, src_l, tgt_l, max_length=36, use_tm=False)
                t_lats.append(time.perf_counter() - t0)
                t_hyps.append(res_m["translated_text"])

                t1 = time.perf_counter()
                if "kha" in (src_l, tgt_l):
                    direction = "kha->en" if src_l == "kha" else "en->kha"
                    hyp_h = khasi_tr.translate(src_txt, direction=direction)
                else:
                    hyp_h = NLLBLocalProvider._translate_sync(src_txt, src_l, tgt_l)
                h_lats.append(time.perf_counter() - t1)
                h_hyps.append(hyp_h)
                refs.append(ref_txt)

        m_trained = TranslationEvaluator.evaluate_all(t_hyps, refs, t_lats)
        m_hybrid = TranslationEvaluator.evaluate_all(h_hyps, refs, h_lats)
        per_lang_results[lang] = {
            "samples": len(refs),
            "trained_seq2seq": m_trained,
            "hybrid_neural": m_hybrid,
        }
        all_trained_hyps.extend(t_hyps)
        all_hybrid_hyps.extend(h_hyps)
        all_refs.extend(refs)
        all_trained_lat.extend(t_lats)
        all_hybrid_lat.extend(h_lats)

        print(
            f"[{lang:3s}] n={len(refs):2d} | Trained chrF++={m_trained['chrf2']:5.2f} ({m_trained['mean_latency_ms']:6.1f}ms) | "
            f"Hybrid chrF++={m_hybrid['chrf2']:5.2f} BLEU={m_hybrid['sacrebleu']:5.2f} ({m_hybrid['mean_latency_ms']:6.1f}ms)"
        )

    overall_trained = TranslationEvaluator.evaluate_all(all_trained_hyps, all_refs, all_trained_lat)
    overall_hybrid = TranslationEvaluator.evaluate_all(all_hybrid_hyps, all_refs, all_hybrid_lat)

    payload = {
        "generated_at": datetime.now().isoformat(),
        "total_eval_directions": len(all_refs),
        "overall_trained_seq2seq": overall_trained,
        "overall_hybrid_neural": overall_hybrid,
        "per_language": per_lang_results,
    }
    os.makedirs(os.path.dirname(BENCHMARK_JSON), exist_ok=True)
    with open(BENCHMARK_JSON, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)

    md_lines = [
        "# Multilingual 20-Language Translation Evaluation Report",
        "",
        f"- **Generated:** {payload['generated_at']}",
        f"- **Held-Out Test Directions Evaluated:** `{len(all_refs)}` across all 19 non-English languages <-> `en` (all 20 languages)",
        f"- **Joint Trained Seq2Seq Overall:** chrF++ `{overall_trained['chrf2']}` | SacreBLEU `{overall_trained['sacrebleu']}` | Mean Latency `{overall_trained['mean_latency_ms']}ms`",
        f"- **Hybrid Neural Stack Overall (NLLB-200 / Khasi CT2 INT8):** chrF++ `{overall_hybrid['chrf2']}` | SacreBLEU `{overall_hybrid['sacrebleu']}` | Token F1 `{overall_hybrid['token_overlap_f1']}%` | Mean Latency `{overall_hybrid['mean_latency_ms']}ms`",
        "",
        "## Per-Language Held-Out Test Metrics",
        "",
        "| Language | Pairs Tested | Trained Seq2Seq chrF++ | Hybrid Stack chrF++ | Hybrid SacreBLEU | Hybrid Mean Latency |",
        "| :--- | ---: | ---: | ---: | ---: | ---: |",
    ]
    for lang in LANGS:
        if lang not in per_lang_results:
            continue
        r = per_lang_results[lang]
        t = r["trained_seq2seq"]
        h = r["hybrid_neural"]
        md_lines.append(
            f"| `{lang}` | {r['samples']} | {t['chrf2']:.2f} | {h['chrf2']:.2f} | {h['sacrebleu']:.2f} | {h['mean_latency_ms']:.1f}ms |"
        )
    with open(EVAL_MD, "w", encoding="utf-8") as f:
        f.write("\n".join(md_lines) + "\n")

    print("\n" + "=" * 72)
    print(f"Overall Hybrid Stack -> chrF++={overall_hybrid['chrf2']} SacreBLEU={overall_hybrid['sacrebleu']} Latency={overall_hybrid['mean_latency_ms']}ms")
    print(f"Written -> {EVAL_MD}")


if __name__ == "__main__":
    main()
