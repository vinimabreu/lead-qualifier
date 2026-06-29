"""Command-line interface.

    lead-qualifier qualify \\
        --source json:leads.json \\
        --criteria criteria.json \\
        --out kept.json

    lead-qualifier eval \\
        --labeled labeled.json \\
        --criteria criteria.json

Exit codes: 0 = ok, 2 = usage/runtime error. The CLI uses the deterministic
:class:`~lead_qualifier.scorers.RuleScorer`, so it needs no API key and runs
fully offline.
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from collections.abc import Sequence
from pathlib import Path
from typing import Any

from . import __version__
from .criteria import Criteria, load_criteria
from .eval import LabeledLead, evaluate
from .models import Lead, lead_digest, verdict_to_dict
from .pipeline import qualify
from .scorers import RuleScorer

EXIT_OK = 0
EXIT_ERROR = 2


def build_parser() -> argparse.ArgumentParser:
    """Build the argparse parser with the ``qualify`` and ``eval`` subcommands."""

    parser = argparse.ArgumentParser(
        prog="lead-qualifier",
        description="Qualify scraped leads and measure the qualifier.",
    )
    parser.add_argument("--version", action="version", version=f"lead-qualifier {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    q = sub.add_parser("qualify", help="qualify a list of leads into kept / dropped")
    q.add_argument(
        "--source",
        required=True,
        help="source URI: json:PATH or csv:PATH",
    )
    q.add_argument("--criteria", required=True, help="path to the criteria JSON file")
    q.add_argument("--out", default=None, help="write kept leads + verdicts to this JSON file")
    q.add_argument("--quiet", action="store_true", help="do not print the digest")

    e = sub.add_parser("eval", help="measure the qualifier against a labeled set")
    e.add_argument(
        "--labeled",
        required=True,
        help="path to the labeled JSON file (leads + gold 'keep' boolean)",
    )
    e.add_argument("--criteria", required=True, help="path to the criteria JSON file")

    return parser


def _load_leads(uri: str) -> list[Lead]:
    """Load leads from a ``json:PATH`` or ``csv:PATH`` source URI."""

    scheme, sep, rest = uri.partition(":")
    if not sep:
        raise ValueError(f"source must look like 'json:path' or 'csv:path', got {uri!r}")
    scheme = scheme.lower()
    path = Path(rest)
    if scheme == "json":
        data = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(data, dict) and "leads" in data:
            data = data["leads"]
        if not isinstance(data, list) or not all(isinstance(item, dict) for item in data):
            raise ValueError(f"{path}: expected a JSON array of objects")
        return data
    if scheme == "csv":
        with path.open(newline="", encoding="utf-8") as handle:
            return list(csv.DictReader(handle))
    raise ValueError(f"unknown source scheme {scheme!r} in {uri!r}")


def _load_labeled(path: str | Path, criteria: Criteria) -> list[LabeledLead]:
    """Load ``(lead, gold_keep)`` pairs from a labeled JSON file.

    Each entry is a lead object with a ``keep`` boolean. The ``keep`` key is
    treated as the gold label and removed from the lead before scoring, so it
    cannot leak into the criteria's text fields.
    """

    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if isinstance(data, dict) and "leads" in data:
        data = data["leads"]
    if not isinstance(data, list):
        raise ValueError(f"{path}: expected a JSON array of labeled leads")

    labeled: list[LabeledLead] = []
    for entry in data:
        if not isinstance(entry, dict) or "keep" not in entry:
            raise ValueError(f"{path}: each labeled lead needs a 'keep' boolean")
        gold = bool(entry["keep"])
        lead = {key: value for key, value in entry.items() if key != "keep"}
        labeled.append((lead, gold))
    return labeled


def _render_qualify(leads: list[Lead], result: Any, criteria: Criteria) -> str:
    """Render a skimmable digest of kept vs dropped leads with reasons."""

    summary = result.summary()
    kept_lines: list[str] = []
    dropped_lines: list[str] = []
    # verdicts is aligned with the input leads, so we can pair them directly.
    for lead, verdict in zip(leads, result.verdicts, strict=True):
        sign = "+" if verdict.keep else "-"
        block = [
            f"  {sign} [{verdict.score:>3}] {lead_digest(lead)}",
            f"        {verdict.reason}",
        ]
        (kept_lines if verdict.keep else dropped_lines).extend(block)

    lines = [
        f"[lead-qualifier] {criteria.name}: "
        f"{summary['kept']} kept, {summary['dropped']} dropped "
        f"(of {summary['total']})",
        "",
        "KEPT:",
        *(kept_lines or ["  (none)"]),
        "",
        "DROPPED:",
        *(dropped_lines or ["  (none)"]),
    ]
    return "\n".join(lines)


def _qualify(args: argparse.Namespace) -> int:
    leads = _load_leads(args.source)
    criteria = load_criteria(args.criteria)
    result = qualify(leads, criteria, RuleScorer())

    if not args.quiet:
        print(_render_qualify(leads, result, criteria))

    if args.out:
        payload = {
            "criteria": criteria.name,
            "summary": result.summary(),
            "kept": result.kept,
            "verdicts": [verdict_to_dict(v) for v in result.verdicts],
        }
        Path(args.out).write_text(json.dumps(payload, indent=2), encoding="utf-8")

    return EXIT_OK


def _eval(args: argparse.Namespace) -> int:
    criteria = load_criteria(args.criteria)
    labeled = _load_labeled(args.labeled, criteria)
    report = evaluate(RuleScorer(), labeled, criteria)
    print(report.render(scorer_name="rule"))
    return EXIT_OK


def main(argv: Sequence[str] | None = None) -> int:
    """Parse arguments, dispatch to a subcommand, and return an exit code."""

    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        if args.command == "qualify":
            return _qualify(args)
        if args.command == "eval":
            return _eval(args)
    except (ValueError, FileNotFoundError, json.JSONDecodeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return EXIT_ERROR
    return EXIT_OK


if __name__ == "__main__":
    raise SystemExit(main())
