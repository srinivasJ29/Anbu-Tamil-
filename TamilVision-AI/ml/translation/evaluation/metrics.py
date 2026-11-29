"""
TamilVision AI - Translation Evaluation Metrics Engine
Computes SacreBLEU, chrF, Token Accuracy, and Inference Latency for Tamil-English Translation.
"""

import time
from typing import Dict, List, Union
import sacrebleu


class TranslationEvaluator:
    """
    Computes standard MT evaluation metrics: SacreBLEU, chrF++, Word Error Rate, and Latency.
    """

    @staticmethod
    def compute_bleu(hypotheses: List[str], references: List[str]) -> float:
        """
        Computes corpus-level SacreBLEU score (0 to 100).
        """
        if not hypotheses or not references:
            return 0.0
        # sacrebleu expects references as a list of reference streams: [[ref1, ref2, ...]]
        bleu = sacrebleu.corpus_bleu(hypotheses, [references])
        return round(bleu.score, 2)

    @staticmethod
    def compute_chrf(hypotheses: List[str], references: List[str]) -> float:
        """
        Computes chrF++ score (character n-gram F-score with word n-grams).
        """
        if not hypotheses or not references:
            return 0.0
        chrf = sacrebleu.corpus_chrf(hypotheses, [references], word_order=2)
        return round(chrf.score, 2)

    @staticmethod
    def compute_token_overlap(hypotheses: List[str], references: List[str]) -> float:
        """
        Computes macro average token precision/recall overlap across references.
        """
        if not hypotheses or not references:
            return 0.0
        overlaps = []
        for hyp, ref in zip(hypotheses, references):
            hyp_words = set(hyp.lower().split())
            ref_words = set(ref.lower().split())
            if not ref_words:
                continue
            intersection = hyp_words.intersection(ref_words)
            precision = len(intersection) / max(1, len(hyp_words))
            recall = len(intersection) / max(1, len(ref_words))
            f1 = (2 * precision * recall) / max(1e-8, (precision + recall))
            overlaps.append(f1)
        return round((sum(overlaps) / max(1, len(overlaps))) * 100, 2)

    @classmethod
    def evaluate_all(
        cls,
        hypotheses: List[str],
        references: List[str],
        latencies: List[float] = None
    ) -> Dict[str, Union[float, int]]:
        """
        Runs comprehensive evaluation and returns structured results.
        """
        bleu_score = cls.compute_bleu(hypotheses, references)
        chrf_score = cls.compute_chrf(hypotheses, references)
        token_f1 = cls.compute_token_overlap(hypotheses, references)

        metrics = {
            "num_samples": len(hypotheses),
            "sacrebleu": bleu_score,
            "chrf2": chrf_score,
            "token_overlap_f1": token_f1
        }

        if latencies and len(latencies) > 0:
            mean_latency_ms = (sum(latencies) / len(latencies)) * 1000.0
            metrics["mean_latency_ms"] = round(mean_latency_ms, 2)
            metrics["total_inference_time_s"] = round(sum(latencies), 2)

        return metrics
