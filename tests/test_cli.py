from __future__ import annotations

import json

from lead_qualifier.cli import EXIT_ERROR, EXIT_OK, main

CRITERIA = {
    "name": "cosmetic-dentistry",
    "include_keywords": ["veneers", "cosmetic", "dentist", "smile", "implant"],
    "exclude_keywords": ["toothpaste", "amazon"],
    "text_fields": ["title", "snippet"],
    "required_fields": ["url"],
    "threshold": 50,
}


def _write(path, payload):
    path.write_text(json.dumps(payload), encoding="utf-8")
    return path


def test_qualify_exits_ok(tmp_path, capsys):
    leads = _write(
        tmp_path / "leads.json",
        [{"title": "veneers cosmetic dentist", "snippet": "", "url": "https://a.example"}],
    )
    crit = _write(tmp_path / "c.json", CRITERIA)
    code = main(["qualify", "--source", f"json:{leads}", "--criteria", str(crit)])
    assert code == EXIT_OK
    out = capsys.readouterr().out
    assert "KEPT:" in out
    assert "DROPPED:" in out


def test_qualify_writes_out_file(tmp_path):
    leads = _write(
        tmp_path / "leads.json",
        [
            {"title": "veneers cosmetic dentist", "snippet": "", "url": "https://a.example"},
            {"title": "veneers toothpaste", "snippet": "", "url": "https://b.example"},
        ],
    )
    crit = _write(tmp_path / "c.json", CRITERIA)
    out = tmp_path / "out.json"
    code = main(
        [
            "qualify",
            "--source",
            f"json:{leads}",
            "--criteria",
            str(crit),
            "--out",
            str(out),
            "--quiet",
        ]
    )
    assert code == EXIT_OK
    payload = json.loads(out.read_text(encoding="utf-8"))
    assert payload["summary"]["kept"] == 1
    assert payload["summary"]["dropped"] == 1
    assert len(payload["verdicts"]) == 2


def test_qualify_csv_source(tmp_path):
    csv_path = tmp_path / "leads.csv"
    csv_path.write_text(
        "title,snippet,url\nveneers cosmetic dentist,,https://a.example\n",
        encoding="utf-8",
    )
    crit = _write(tmp_path / "c.json", CRITERIA)
    code = main(
        ["qualify", "--source", f"csv:{csv_path}", "--criteria", str(crit), "--quiet"]
    )
    assert code == EXIT_OK


def test_eval_exits_ok(tmp_path, capsys):
    labeled = _write(
        tmp_path / "labeled.json",
        [
            {"title": "veneers cosmetic dentist", "url": "https://a.example", "keep": True},
            {"title": "veneers toothpaste", "url": "https://b.example", "keep": False},
        ],
    )
    crit = _write(tmp_path / "c.json", CRITERIA)
    code = main(["eval", "--labeled", str(labeled), "--criteria", str(crit)])
    assert code == EXIT_OK
    assert "precision" in capsys.readouterr().out


def test_bad_source_returns_error(tmp_path):
    crit = _write(tmp_path / "c.json", CRITERIA)
    code = main(
        ["qualify", "--source", "json:/no/such/file.json", "--criteria", str(crit)]
    )
    assert code == EXIT_ERROR


def test_unknown_scheme_returns_error(tmp_path):
    leads = _write(tmp_path / "leads.json", [{"url": "x"}])
    crit = _write(tmp_path / "c.json", CRITERIA)
    code = main(["qualify", "--source", f"xml:{leads}", "--criteria", str(crit)])
    assert code == EXIT_ERROR


def test_eval_missing_keep_label_returns_error(tmp_path):
    labeled = _write(tmp_path / "labeled.json", [{"title": "x", "url": "y"}])
    crit = _write(tmp_path / "c.json", CRITERIA)
    code = main(["eval", "--labeled", str(labeled), "--criteria", str(crit)])
    assert code == EXIT_ERROR


def test_bad_criteria_returns_error(tmp_path):
    leads = _write(tmp_path / "leads.json", [{"url": "x"}])
    bad = tmp_path / "c.json"
    bad.write_text("{ not json", encoding="utf-8")
    code = main(["qualify", "--source", f"json:{leads}", "--criteria", str(bad)])
    assert code == EXIT_ERROR
