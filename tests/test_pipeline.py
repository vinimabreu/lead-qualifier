from __future__ import annotations

from lead_qualifier import RuleScorer, qualify


def test_kept_dropped_split(criteria, good_lead, toothpaste_lead):
    result = qualify([good_lead, toothpaste_lead], criteria, RuleScorer())
    assert result.kept == [good_lead]
    assert result.dropped == [toothpaste_lead]


def test_verdict_per_lead(criteria, good_lead, toothpaste_lead):
    result = qualify([good_lead, toothpaste_lead], criteria, RuleScorer())
    assert len(result.verdicts) == 2


def test_order_preserved_in_kept(criteria):
    leads = [
        {"title": "veneers cosmetic", "url": "https://a.example"},
        {"title": "cosmetic dentist", "url": "https://b.example"},
        {"title": "smile implant", "url": "https://c.example"},
    ]
    result = qualify(leads, criteria, RuleScorer())
    urls = [lead["url"] for lead in result.kept]
    assert urls == ["https://a.example", "https://b.example", "https://c.example"]


def test_summary_counts(criteria, good_lead, toothpaste_lead):
    result = qualify([good_lead, toothpaste_lead, good_lead], criteria, RuleScorer())
    assert result.summary() == {"total": 3, "kept": 2, "dropped": 1}


def test_empty_input(criteria):
    result = qualify([], criteria, RuleScorer())
    assert result.summary() == {"total": 0, "kept": 0, "dropped": 0}
    assert result.keep_rate() == 0.0


def test_keep_rate(criteria, good_lead, toothpaste_lead):
    result = qualify([good_lead, toothpaste_lead], criteria, RuleScorer())
    assert result.keep_rate() == 0.5


def test_verdicts_aligned_with_input(criteria, good_lead, toothpaste_lead):
    result = qualify([good_lead, toothpaste_lead], criteria, RuleScorer())
    assert result.verdicts[0].keep is True
    assert result.verdicts[1].keep is False
