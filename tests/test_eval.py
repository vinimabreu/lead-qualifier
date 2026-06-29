from __future__ import annotations

import math

from lead_qualifier import Criteria, EvalReport, RuleScorer, evaluate


def test_handbuilt_matrix_precision():
    # tp=8, fp=2, tn=5, fn=2 -> precision 0.8, recall 0.8, f1 0.8, accuracy ~0.765
    report = EvalReport(tp=8, fp=2, tn=5, fn=2)
    assert math.isclose(report.precision, 0.8)


def test_handbuilt_matrix_recall():
    report = EvalReport(tp=8, fp=2, tn=5, fn=2)
    assert math.isclose(report.recall, 0.8)


def test_handbuilt_matrix_f1():
    report = EvalReport(tp=8, fp=2, tn=5, fn=2)
    assert math.isclose(report.f1, 0.8)


def test_handbuilt_matrix_accuracy():
    report = EvalReport(tp=8, fp=2, tn=5, fn=2)
    assert math.isclose(report.accuracy, 13 / 17)


def test_perfect_matrix():
    report = EvalReport(tp=5, fp=0, tn=5, fn=0)
    assert report.precision == 1.0
    assert report.recall == 1.0
    assert report.f1 == 1.0
    assert report.accuracy == 1.0


def test_asymmetric_matrix_f1():
    # precision = 3/(3+1) = 0.75, recall = 3/(3+3) = 0.5, f1 = 0.6
    report = EvalReport(tp=3, fp=1, tn=4, fn=3)
    assert math.isclose(report.precision, 0.75)
    assert math.isclose(report.recall, 0.5)
    assert math.isclose(report.f1, 0.6)


def test_zero_division_is_safe():
    report = EvalReport(tp=0, fp=0, tn=0, fn=0)
    assert report.precision == 0.0
    assert report.recall == 0.0
    assert report.f1 == 0.0
    assert report.accuracy == 0.0


def test_total_property():
    assert EvalReport(tp=1, fp=2, tn=3, fn=4).total == 10


def test_to_dict_rounds():
    d = EvalReport(tp=1, fp=2, tn=0, fn=0).to_dict()
    assert d["precision"] == round(1 / 3, 4)
    assert d["tp"] == 1


def test_render_contains_metrics():
    text = EvalReport(tp=5, fp=0, tn=5, fn=0).render(scorer_name="rule")
    assert "precision" in text
    assert "rule" in text


def test_evaluate_with_rule_scorer(criteria):
    labeled = [
        ({"title": "veneers cosmetic dentist", "url": "https://a.example"}, True),
        ({"title": "veneers toothpaste", "url": "https://b.example"}, False),
        ({"title": "local plumber", "url": "https://c.example"}, False),
    ]
    report = evaluate(RuleScorer(), labeled, criteria)
    assert report.tp == 1
    assert report.tn == 2
    assert report.fp == 0
    assert report.fn == 0


def test_evaluate_counts_false_negative(criteria):
    # A real lead that the keyword rule misses (synonyms) is a false negative.
    labeled = [
        ({"title": "porcelain laminates studio", "url": "https://a.example"}, True),
    ]
    report = evaluate(RuleScorer(), labeled, criteria)
    assert report.fn == 1
    assert report.tp == 0


def test_evaluate_counts_false_positive(criteria):
    # Keyword-stuffed spam the rule keeps but gold says drop is a false positive.
    labeled = [
        ({"title": "cheap veneers cosmetic dentist smile", "url": "https://a.example"}, False),
    ]
    report = evaluate(RuleScorer(), labeled, criteria)
    assert report.fp == 1


def test_evaluate_empty_labeled_set():
    criteria = Criteria(name="x", text_fields=["title"])
    report = evaluate(RuleScorer(), [], criteria)
    assert report.total == 0
