import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from evaluation.metrics import compute_bleu4, compute_rouge, compute_token_f1, evaluate_response


def test_identical_strings_score_near_perfect():
    text = "The patient should rest, hydrate, and avoid bright light."
    scores = evaluate_response(text, text)
    assert scores["rouge_l"] > 0.99
    assert scores["token_f1"] > 0.99


def test_unrelated_strings_score_low():
    reference = "Patients with mild headaches should rest and hydrate."
    hypothesis = "The clinic stock count is updated every Friday."
    scores = evaluate_response(reference, hypothesis)
    assert scores["rouge_l"] < 0.3
    assert scores["token_f1"] < 0.3


def test_partial_overlap_scores_between_extremes():
    reference = "Digital patient records are backed up daily at 11 PM."
    hypothesis = "Patient records are backed up every day at 11 PM offsite."
    scores = evaluate_response(reference, hypothesis)
    assert 0.3 < scores["rouge_l"] < 1.0
    assert 0.3 < scores["token_f1"] < 1.0


def test_compute_token_f1_handles_empty_hypothesis():
    assert compute_token_f1("some reference text", "") == 0.0


def test_compute_rouge_returns_all_three_variants():
    rouge = compute_rouge("a b c d", "a b c d")
    assert set(rouge.keys()) == {"rouge1", "rouge2", "rougeL"}


def test_compute_bleu4_is_bounded():
    score = compute_bleu4("a b c d e f g h", "a b c d e f g h")
    assert 0.0 <= score <= 1.0
