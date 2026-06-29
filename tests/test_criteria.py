from __future__ import annotations

import json

import pytest

from lead_qualifier import Criteria, load_criteria


def test_searchable_text_lowercases_and_joins(criteria):
    lead = {"title": "Veneers HERE", "snippet": "Cosmetic Dentist"}
    text = criteria.searchable_text(lead)
    assert text == "veneers here\ncosmetic dentist"


def test_searchable_text_skips_missing_and_nonstring(criteria):
    lead = {"title": "Smile", "snippet": None, "rank": 3}
    assert criteria.searchable_text(lead) == "smile"


def test_searchable_text_only_uses_text_fields(criteria):
    lead = {"title": "Smile", "body": "toothpaste"}
    # 'body' is not in text_fields, so the excluded word should not appear.
    assert "toothpaste" not in criteria.searchable_text(lead)


def test_missing_required_reports_absent_field(criteria):
    assert criteria.missing_required({"title": "x"}) == ["url"]


def test_missing_required_treats_empty_string_as_missing(criteria):
    assert criteria.missing_required({"url": "   "}) == ["url"]


def test_missing_required_empty_when_present(criteria):
    assert criteria.missing_required({"url": "https://x.example"}) == []


def test_load_criteria_reads_all_fields(tmp_path):
    path = tmp_path / "c.json"
    path.write_text(
        json.dumps(
            {
                "name": "n",
                "description": "d",
                "include_keywords": ["a"],
                "exclude_keywords": ["b"],
                "text_fields": ["title"],
                "required_fields": ["url"],
                "threshold": 70,
            }
        ),
        encoding="utf-8",
    )
    c = load_criteria(path)
    assert c.name == "n"
    assert c.include_keywords == ["a"]
    assert c.exclude_keywords == ["b"]
    assert c.threshold == 70


def test_load_criteria_defaults(tmp_path):
    path = tmp_path / "c.json"
    path.write_text(json.dumps({"name": "n"}), encoding="utf-8")
    c = load_criteria(path)
    assert c.threshold == 50
    assert c.include_keywords == []


def test_load_criteria_ignores_unknown_keys(tmp_path):
    path = tmp_path / "c.json"
    path.write_text(json.dumps({"name": "n", "notes": "extra"}), encoding="utf-8")
    assert isinstance(load_criteria(path), Criteria)


def test_load_criteria_requires_name(tmp_path):
    path = tmp_path / "c.json"
    path.write_text(json.dumps({"description": "x"}), encoding="utf-8")
    with pytest.raises(ValueError):
        load_criteria(path)


def test_load_criteria_rejects_non_object(tmp_path):
    path = tmp_path / "c.json"
    path.write_text(json.dumps([1, 2, 3]), encoding="utf-8")
    with pytest.raises(ValueError):
        load_criteria(path)


def test_load_criteria_rejects_non_list_keyword_field(tmp_path):
    path = tmp_path / "c.json"
    path.write_text(json.dumps({"name": "n", "include_keywords": "a"}), encoding="utf-8")
    with pytest.raises(ValueError):
        load_criteria(path)
