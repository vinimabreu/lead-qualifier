from __future__ import annotations

from lead_qualifier import Criteria, LLMScorer, RuleScorer


def test_include_hit_keeps(good_lead, criteria):
    verdict = RuleScorer().score(good_lead, criteria)
    assert verdict.keep is True
    assert verdict.score >= criteria.threshold


def test_exclude_hard_drops_to_zero(toothpaste_lead, criteria):
    verdict = RuleScorer().score(toothpaste_lead, criteria)
    assert verdict.keep is False
    assert verdict.score == 0
    assert "toothpaste" in verdict.matched


def test_exclude_wins_even_with_many_include_hits(criteria):
    # Lots of include words, but one exclude word should still hard-drop.
    lead = {
        "title": "Veneers Cosmetic Dentist Implant Smile",
        "snippet": "available on amazon",
        "url": "https://x.example",
    }
    verdict = RuleScorer().score(lead, criteria)
    assert verdict.keep is False
    assert verdict.score == 0


def test_matched_lists_include_hits(good_lead, criteria):
    verdict = RuleScorer().score(good_lead, criteria)
    assert "veneers" in verdict.matched
    assert "cosmetic" in verdict.matched


def test_threshold_boundary_keeps_at_exactly_threshold(criteria):
    # Two include hits -> 50, which equals the threshold of 50 -> keep.
    lead = {"title": "cosmetic dentist", "snippet": "", "url": "https://x.example"}
    verdict = RuleScorer().score(lead, criteria)
    assert verdict.score == 50
    assert verdict.keep is True


def test_just_below_threshold_drops(criteria):
    # One include hit -> 25, below the threshold of 50 -> drop.
    lead = {"title": "cosmetic clinic", "snippet": "", "url": "https://x.example"}
    verdict = RuleScorer().score(lead, criteria)
    assert verdict.score == 25
    assert verdict.keep is False


def test_missing_required_field_penalizes_and_blocks_keep(criteria):
    # Strong include match, but the required url is missing -> penalised + not kept.
    lead = {"title": "veneers cosmetic dentist implant smile", "snippet": ""}
    verdict = RuleScorer().score(lead, criteria)
    assert verdict.keep is False
    assert "url" in verdict.reason


def test_missing_required_subtracts_from_score(criteria):
    full = {"title": "cosmetic dentist", "snippet": "", "url": "https://x.example"}
    no_url = {"title": "cosmetic dentist", "snippet": ""}
    assert RuleScorer().score(no_url, criteria).score < RuleScorer().score(full, criteria).score


def test_no_include_hits_scores_zero(criteria):
    lead = {"title": "local plumber", "snippet": "pipes", "url": "https://x.example"}
    verdict = RuleScorer().score(lead, criteria)
    assert verdict.score == 0
    assert verdict.keep is False


def test_score_is_capped_at_100(criteria):
    lead = {
        "title": "veneers cosmetic dentist implant smile",
        "snippet": "veneers cosmetic dentist implant smile",
        "url": "https://x.example",
    }
    assert RuleScorer().score(lead, criteria).score == 100


def test_rule_scorer_is_deterministic(good_lead, criteria):
    a = RuleScorer().score(good_lead, criteria)
    b = RuleScorer().score(good_lead, criteria)
    assert (a.score, a.keep, a.reason, a.matched) == (b.score, b.keep, b.reason, b.matched)


def test_rule_scorer_name(good_lead, criteria):
    assert RuleScorer().score(good_lead, criteria).scorer == "rule"


def test_reason_mentions_decision(good_lead, criteria):
    assert "kept" in RuleScorer().score(good_lead, criteria).reason


# ---- LLMScorer with a fake injected callable ----


def _fake_llm(response: str):
    def _call(_prompt: str) -> str:
        return response

    return _call


def test_llm_scorer_parses_clean_json(good_lead, criteria):
    llm = _fake_llm('{"score": 88, "keep": true, "reason": "real practice"}')
    verdict = LLMScorer(llm).score(good_lead, criteria)
    assert verdict.score == 88
    assert verdict.keep is True
    assert verdict.reason == "real practice"
    assert verdict.scorer == "llm"


def test_llm_scorer_parses_json_in_prose(good_lead, criteria):
    llm = _fake_llm('Sure! Here you go:\n{"score": 12, "keep": false, "reason": "toothpaste"} done')
    verdict = LLMScorer(llm).score(good_lead, criteria)
    assert verdict.score == 12
    assert verdict.keep is False


def test_llm_scorer_clamps_out_of_range_score(good_lead, criteria):
    llm = _fake_llm('{"score": 250, "keep": true, "reason": "x"}')
    assert LLMScorer(llm).score(good_lead, criteria).score == 100


def test_llm_scorer_unparseable_falls_back_to_drop(good_lead, criteria):
    verdict = LLMScorer(_fake_llm("no json here, sorry")).score(good_lead, criteria)
    assert verdict.keep is False
    assert verdict.score == 0
    assert "parsed" in verdict.reason


def test_llm_scorer_derives_keep_from_threshold_when_absent(good_lead, criteria):
    llm = _fake_llm('{"score": 70, "reason": "looks good"}')
    verdict = LLMScorer(llm).score(good_lead, criteria)
    assert verdict.keep is True


def test_llm_scorer_drops_low_score_without_keep_flag(good_lead, criteria):
    llm = _fake_llm('{"score": 20, "reason": "weak"}')
    assert LLMScorer(llm).score(good_lead, criteria).keep is False


def test_llm_scorer_handles_callable_raising(good_lead, criteria):
    def boom(_prompt: str) -> str:
        raise RuntimeError("network down")

    verdict = LLMScorer(boom).score(good_lead, criteria)
    assert verdict.keep is False
    assert "failed" in verdict.reason


def test_llm_scorer_receives_a_prompt(good_lead, criteria):
    seen = {}

    def capture(prompt: str) -> str:
        seen["prompt"] = prompt
        return '{"score": 1, "keep": false, "reason": "x"}'

    LLMScorer(capture).score(good_lead, criteria)
    assert "CRITERIA" in seen["prompt"]
    assert criteria.name in seen["prompt"]


def test_llm_scorer_carries_matched_when_provided(good_lead, criteria):
    llm = _fake_llm('{"score": 90, "keep": true, "reason": "ok", "matched": ["veneers"]}')
    assert LLMScorer(llm).score(good_lead, criteria).matched == ["veneers"]


def test_scorers_satisfy_protocol():
    from lead_qualifier import Scorer

    assert isinstance(RuleScorer(), Scorer)
    assert isinstance(LLMScorer(_fake_llm("{}")), Scorer)


def test_empty_criteria_keeps_nothing_strongly():
    empty = Criteria(name="empty", text_fields=["title"], threshold=50)
    lead = {"title": "anything", "url": "https://x.example"}
    assert RuleScorer().score(lead, empty).keep is False
