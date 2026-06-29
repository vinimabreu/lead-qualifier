from __future__ import annotations

from lead_qualifier import Verdict, clamp_score, lead_digest, verdict_to_dict


def test_clamp_score_within_range():
    assert clamp_score(50) == 50


def test_clamp_score_caps_high():
    assert clamp_score(150) == 100


def test_clamp_score_floors_low():
    assert clamp_score(-20) == 0


def test_clamp_score_rounds_floats():
    assert clamp_score(49.6) == 50


def test_verdict_clamps_score_on_construction():
    v = Verdict(score=999, keep=True, reason="x")
    assert v.score == 100


def test_verdict_defaults_matched_and_scorer():
    v = Verdict(score=10, keep=False, reason="x")
    assert v.matched == []
    assert v.scorer == ""


def test_verdict_to_dict_roundtrips_fields():
    v = Verdict(score=80, keep=True, reason="ok", matched=["a"], scorer="rule")
    d = verdict_to_dict(v)
    assert d == {
        "score": 80,
        "keep": True,
        "reason": "ok",
        "matched": ["a"],
        "scorer": "rule",
    }


def test_lead_digest_prefers_title():
    assert lead_digest({"title": "Clinic", "name": "X"}) == "Clinic"


def test_lead_digest_falls_back_to_name():
    assert lead_digest({"name": "Clinic"}) == "Clinic"


def test_lead_digest_falls_back_to_url():
    assert lead_digest({"url": "https://x.example"}) == "https://x.example"


def test_lead_digest_empty_lead():
    assert lead_digest({}) == "(lead)"
