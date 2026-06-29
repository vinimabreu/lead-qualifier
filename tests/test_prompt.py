from __future__ import annotations

from lead_qualifier import build_prompt, parse_verdict


def test_build_prompt_contains_criteria_and_lead(criteria, good_lead):
    prompt = build_prompt(good_lead, criteria)
    assert criteria.name in prompt
    assert good_lead["title"] in prompt
    assert "JSON" in prompt


def test_build_prompt_lists_keywords(criteria, good_lead):
    prompt = build_prompt(good_lead, criteria)
    assert "veneers" in prompt
    assert "toothpaste" in prompt


def test_build_prompt_handles_empty_lead(criteria):
    prompt = build_prompt({}, criteria)
    assert "empty lead" in prompt


def test_parse_clean_json():
    v = parse_verdict('{"score": 75, "keep": true, "reason": "fit"}', "llm")
    assert v.score == 75
    assert v.keep is True
    assert v.reason == "fit"
    assert v.scorer == "llm"


def test_parse_json_embedded_in_text():
    text = 'Reasoning... final answer: {"score": 40, "keep": false, "reason": "spam"} thanks'
    v = parse_verdict(text, "llm")
    assert v.score == 40
    assert v.keep is False


def test_parse_json_in_code_fence():
    text = '```json\n{"score": 60, "keep": true, "reason": "ok"}\n```'
    v = parse_verdict(text, "llm")
    assert v.score == 60


def test_parse_handles_braces_inside_reason_string():
    text = '{"score": 30, "keep": false, "reason": "looks like {junk}"}'
    v = parse_verdict(text, "llm")
    assert v.score == 30
    assert v.reason == "looks like {junk}"


def test_parse_invalid_falls_back():
    v = parse_verdict("absolutely no json", "llm")
    assert v.keep is False
    assert v.score == 0
    assert "parsed" in v.reason


def test_parse_empty_string_falls_back():
    v = parse_verdict("", "llm")
    assert v.keep is False


def test_parse_clamps_score():
    v = parse_verdict('{"score": -5, "keep": false, "reason": "x"}', "llm")
    assert v.score == 0


def test_parse_derives_keep_from_threshold():
    v = parse_verdict('{"score": 55, "reason": "x"}', "llm", threshold=50)
    assert v.keep is True


def test_parse_derives_drop_from_threshold():
    v = parse_verdict('{"score": 49, "reason": "x"}', "llm", threshold=50)
    assert v.keep is False


def test_parse_missing_reason_gets_placeholder():
    v = parse_verdict('{"score": 70, "keep": true}', "llm")
    assert v.reason == "no reason given"


def test_parse_non_numeric_score_defaults_zero():
    v = parse_verdict('{"score": "high", "keep": true, "reason": "x"}', "llm")
    assert v.score == 0


def test_parse_ignores_trailing_garbage_object():
    # First balanced object wins; a later malformed one must not break parsing.
    text = '{"score": 80, "keep": true, "reason": "ok"} {bad'
    v = parse_verdict(text, "llm")
    assert v.score == 80


def test_parse_skips_non_object_before_object():
    text = 'list: [1, 2, 3] then {"score": 33, "keep": false, "reason": "x"}'
    v = parse_verdict(text, "llm")
    assert v.score == 33
