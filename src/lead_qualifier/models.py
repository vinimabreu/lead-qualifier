"""Data model for lead qualification.

A :data:`Lead` is just a flat-ish mapping (one scraped record). A
:class:`Verdict` is what a scorer returns for one lead: a 0-100 relevance
score, a keep/drop decision, a short human reason, which terms matched, and
the name of the scorer that produced it.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

# A lead is one scraped record: a flat-ish mapping of field name to value.
Lead = dict[str, Any]


@dataclass
class Verdict:
    """The judgement a scorer makes about a single lead.

    Attributes:
        score: Relevance from 0 (irrelevant) to 100 (clear fit).
        keep: Whether the lead should be kept. A scorer may keep below its
            threshold, or drop above it (a hard exclude wins regardless).
        reason: A short, human-readable explanation of the decision.
        matched: The criteria terms (or signals) that fired for this lead.
        scorer: The name of the scorer that produced this verdict.
    """

    score: int
    keep: bool
    reason: str
    matched: list[str] = field(default_factory=list)
    scorer: str = ""

    def __post_init__(self) -> None:
        # Scores are always clamped to the documented 0-100 range so callers
        # never have to defend against a runaway value from an LLM.
        self.score = clamp_score(self.score)


def clamp_score(value: int | float) -> int:
    """Clamp any numeric score into the inclusive 0-100 integer range."""

    return max(0, min(100, int(round(value))))


def verdict_to_dict(verdict: Verdict) -> dict[str, Any]:
    """Serialise a :class:`Verdict` into JSON-friendly primitives."""

    return {
        "score": verdict.score,
        "keep": verdict.keep,
        "reason": verdict.reason,
        "matched": list(verdict.matched),
        "scorer": verdict.scorer,
    }


def lead_digest(lead: Lead, *, label_fields: tuple[str, ...] = ("title", "name")) -> str:
    """Return a short, skimmable label for a lead, for digests and logs."""

    for field_name in label_fields:
        value = lead.get(field_name)
        if isinstance(value, str) and value.strip():
            return value.strip()
    url = lead.get("url")
    if isinstance(url, str) and url.strip():
        return url.strip()
    return "(lead)"
