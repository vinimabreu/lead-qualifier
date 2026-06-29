"""End-to-end demo, fully deterministic, key-free, and offline.

Two acts:

  1. Qualify a noisy scraped list of cosmetic-dentistry leads. The list
     contains traps a naive keyword filter gets wrong: a toothpaste product
     that says "veneers", a Wikipedia article, a job vacancy. Watch the
     RuleScorer keep the real practices and drop the traps, with a reason for
     each.
  2. Measure the qualifier against a labeled set and print precision, recall,
     f1, and accuracy. The labeled set includes harder cases (a real practice
     that uses synonyms, a keyword-stuffed spam page) so the metrics are
     honest rather than a perfect 1.0.

    python examples/demo.py

No network, no API keys.
"""

from __future__ import annotations

import json
from pathlib import Path

from lead_qualifier import (
    RuleScorer,
    evaluate,
    lead_digest,
    load_criteria,
    qualify,
)

HERE = Path(__file__).parent


def _load_labeled(path: Path) -> list[tuple[dict, bool]]:
    data = json.loads(path.read_text(encoding="utf-8"))
    labeled: list[tuple[dict, bool]] = []
    for entry in data:
        gold = bool(entry["keep"])
        lead = {key: value for key, value in entry.items() if key != "keep"}
        labeled.append((lead, gold))
    return labeled


def main() -> None:
    """Run the qualify + eval demo and print both reports."""

    criteria = load_criteria(HERE / "criteria.json")
    leads = json.loads((HERE / "leads.json").read_text(encoding="utf-8"))
    scorer = RuleScorer()

    print("=== Act 1: qualify a noisy scraped list ===\n")
    result = qualify(leads, criteria, scorer)
    summary = result.summary()
    print(
        f"{summary['kept']} kept, {summary['dropped']} dropped "
        f"(of {summary['total']}) against '{criteria.name}'\n"
    )

    print("KEPT:")
    for lead, verdict in zip(leads, result.verdicts, strict=True):
        if verdict.keep:
            print(f"  + [{verdict.score:>3}] {lead_digest(lead)}")
            print(f"        {verdict.reason}")

    print("\nDROPPED:")
    for lead, verdict in zip(leads, result.verdicts, strict=True):
        if not verdict.keep:
            print(f"  - [{verdict.score:>3}] {lead_digest(lead)}")
            print(f"        {verdict.reason}")

    print("\n=== Act 2: measure the qualifier ===\n")
    labeled = _load_labeled(HERE / "labeled.json")
    report = evaluate(scorer, labeled, criteria)
    print(report.render(scorer_name="rule"))


if __name__ == "__main__":
    main()
