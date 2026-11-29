"""
Quantitative OCR Evaluation Metrics Module
Computes Character Error Rate (CER), Word Error Rate (WER), and Line Accuracy
using exact Levenshtein edit distance calculations.
"""

import unicodedata
import numpy as np


def levenshtein_distance(seq1: list, seq2: list) -> tuple[int, int, int, int]:
    """
    Computes minimum edit distance between two sequences.
    Returns: (total_distance, substitutions, deletions, insertions)
    """
    n, m = len(seq1), len(seq2)
    # DP matrix: (n+1) x (m+1)
    dp = np.zeros((n + 1, m + 1), dtype=int)

    for i in range(n + 1):
        dp[i][0] = i
    for j in range(m + 1):
        dp[0][j] = j

    for i in range(1, n + 1):
        for j in range(1, m + 1):
            if seq1[i - 1] == seq2[j - 1]:
                cost = 0
            else:
                cost = 1
            dp[i][j] = min(
                dp[i - 1][j] + 1,      # deletion
                dp[i][j - 1] + 1,      # insertion
                dp[i - 1][j - 1] + cost # substitution
            )

    return int(dp[n][m])


def compute_cer(reference: str, hypothesis: str) -> float:
    """
    Computes Character Error Rate (CER) = Edit_Distance(ref, hyp) / len(ref).
    Normalizes both strings to canonical Unicode NFC before comparison.
    """
    ref_norm = unicodedata.normalize("NFC", reference).strip()
    hyp_norm = unicodedata.normalize("NFC", hypothesis).strip()

    if not ref_norm:
        return 0.0 if not hyp_norm else 1.0

    ref_chars = list(ref_norm)
    hyp_chars = list(hyp_norm)

    dist = levenshtein_distance(ref_chars, hyp_chars)
    return round(float(dist / len(ref_chars)), 4)


def compute_wer(reference: str, hypothesis: str) -> float:
    """
    Computes Word Error Rate (WER) = Edit_Distance(ref_words, hyp_words) / len(ref_words).
    """
    ref_words = unicodedata.normalize("NFC", reference).strip().split()
    hyp_words = unicodedata.normalize("NFC", hypothesis).strip().split()

    if not ref_words:
        return 0.0 if not hyp_words else 1.0

    dist = levenshtein_distance(ref_words, hyp_words)
    return round(float(dist / len(ref_words)), 4)


def compute_line_accuracy(reference: str, hypothesis: str) -> float:
    """Returns 1.0 if hypothesis exactly matches reference (ignoring surrounding whitespace), else 0.0."""
    ref_norm = unicodedata.normalize("NFC", reference).strip()
    hyp_norm = unicodedata.normalize("NFC", hypothesis).strip()
    return 1.0 if ref_norm == hyp_norm else 0.0


def evaluate_ocr_corpus(predictions: list[dict]) -> dict:
    """
    Computes macro and micro CER, WER, exact line accuracy, and latency across a test corpus.
    predictions format:
      [{"reference": str, "hypothesis": str, "latency_ms": float, ...}]
    """
    if not predictions:
        return {"error": "Empty predictions list"}

    total_ref_chars = 0
    total_char_dist = 0

    total_ref_words = 0
    total_word_dist = 0

    exact_matches = 0
    latencies = []
    per_sample_results = []

    for item in predictions:
        ref = item.get("reference", "")
        hyp = item.get("hypothesis", "")
        lat = item.get("latency_ms", 0.0)
        latencies.append(lat)

        cer = compute_cer(ref, hyp)
        wer = compute_wer(ref, hyp)
        is_exact = compute_line_accuracy(ref, hyp)

        if is_exact:
            exact_matches += 1

        ref_chars = list(unicodedata.normalize("NFC", ref).strip())
        hyp_chars = list(unicodedata.normalize("NFC", hyp).strip())
        total_ref_chars += len(ref_chars)
        total_char_dist += levenshtein_distance(ref_chars, hyp_chars)

        ref_words = unicodedata.normalize("NFC", ref).strip().split()
        hyp_words = unicodedata.normalize("NFC", hyp).strip().split()
        total_ref_words += len(ref_words)
        total_word_dist += levenshtein_distance(ref_words, hyp_words)

        per_sample_results.append({
            "reference": ref,
            "hypothesis": hyp,
            "cer": cer,
            "wer": wer,
            "exact_match": bool(is_exact),
            "latency_ms": lat,
            "file": item.get("file", ""),
        })

    micro_cer = round(total_char_dist / max(total_ref_chars, 1), 4)
    micro_wer = round(total_word_dist / max(total_ref_words, 1), 4)
    exact_accuracy = round(exact_matches / len(predictions), 4)
    avg_latency = round(float(np.mean(latencies)), 2) if latencies else 0.0

    return {
        "sample_count": len(predictions),
        "micro_cer": micro_cer,
        "character_accuracy": round(1.0 - min(micro_cer, 1.0), 4),
        "micro_wer": micro_wer,
        "word_accuracy": round(1.0 - min(micro_wer, 1.0), 4),
        "exact_line_accuracy": exact_accuracy,
        "mean_latency_ms": avg_latency,
        "total_reference_characters": total_ref_chars,
        "total_reference_words": total_ref_words,
        "details": per_sample_results,
    }
