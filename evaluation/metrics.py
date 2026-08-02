"""Lexical evaluation metrics: BLEU-4, ROUGE-1/2/L, token-level F1.

Ported from `wk3/monday/evaluator.py` — the scoring logic there is already
correct, this just relocates it into the capstone package and adds type
hints. See `tests/test_metrics.py` for regression coverage.
"""

from __future__ import annotations

import string
from collections import Counter

import nltk
from nltk.translate.bleu_score import SmoothingFunction, sentence_bleu
from rouge_score import rouge_scorer

for _pkg in ("punkt", "punkt_tab"):
    try:
        nltk.download(_pkg, quiet=True)
    except Exception:
        pass


def compute_bleu4(reference: str, hypothesis: str) -> float:
    """BLEU-4: precision of 4-gram overlap between hypothesis and reference."""
    ref_tokens = nltk.word_tokenize(reference.lower())
    hyp_tokens = nltk.word_tokenize(hypothesis.lower())
    smoother = SmoothingFunction().method1
    return sentence_bleu(
        [ref_tokens], hyp_tokens, weights=(0.25, 0.25, 0.25, 0.25), smoothing_function=smoother
    )


def compute_rouge(reference: str, hypothesis: str) -> dict[str, float]:
    """ROUGE-1, ROUGE-2, and ROUGE-L F1 scores."""
    scorer = rouge_scorer.RougeScorer(["rouge1", "rouge2", "rougeL"], use_stemmer=True)
    scores = scorer.score(reference, hypothesis)
    return {k: round(v.fmeasure, 4) for k, v in scores.items()}


def _normalise(text: str) -> list[str]:
    text = "".join(ch for ch in text.lower() if ch not in string.punctuation)
    return text.split()


def compute_token_f1(reference: str, hypothesis: str) -> float:
    """Token-level F1 between the (punctuation-stripped) reference and hypothesis."""
    ref_tokens, hyp_tokens = _normalise(reference), _normalise(hypothesis)
    shared = sum((Counter(hyp_tokens) & Counter(ref_tokens)).values())
    if shared == 0 or not hyp_tokens or not ref_tokens:
        return 0.0
    precision = shared / len(hyp_tokens)
    recall = shared / len(ref_tokens)
    return round(2 * precision * recall / (precision + recall), 4)


def evaluate_response(reference: str, hypothesis: str) -> dict[str, float]:
    """Aggregate all lexical metrics for one (reference, hypothesis) pair."""
    rouge = compute_rouge(reference, hypothesis)
    return {
        "bleu_4": round(compute_bleu4(reference, hypothesis), 4),
        "rouge_1": rouge["rouge1"],
        "rouge_2": rouge["rouge2"],
        "rouge_l": rouge["rougeL"],
        "token_f1": compute_token_f1(reference, hypothesis),
    }
