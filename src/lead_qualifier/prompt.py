"""Prompt construction and verdict parsing for the LLM scorer.

The package never imports a provider SDK. Instead it builds a plain-text
prompt with :func:`build_prompt`, hands it to an injected ``Callable[[str],
str]``, and parses whatever comes back with :func:`parse_verdict`. The parser
is deliberately forgiving: a model often wraps its JSON in prose or a code
fence, so we extract the first balanced JSON object rather than trusting the
whole response to be clean.
"""

from __future__ import annotations

import json
from typing import Any

from .criteria import Criteria
from .models import Lead, Verdict, clamp_score, lead_digest

_INSTRUCTIONS = """\
You qualify scraped leads against a set of criteria. Decide whether the lead
is a real, relevant match, then reply with ONE JSON object and nothing else:

{"score": <int 0-100>, "keep": <true|false>, "reason": "<short reason>"}

Rules:
- score is your confidence the lead is a genuine match, 0 (no) to 100 (yes).
- keep is true only if the lead is actually the thing the criteria describe.
- A page that merely mentions a keyword while selling something else is NOT a
  match (for example a page that says "veneers" but sells toothpaste).
- Keep the reason to one short sentence."""


def build_prompt(lead: Lead, criteria: Criteria) -> str:
    """Build the text prompt sent to the injected LLM for one lead."""

    fields_note = ", ".join(criteria.text_fields) or "all fields"
    include = ", ".join(criteria.include_keywords) or "(none given)"
    exclude = ", ".join(criteria.exclude_keywords) or "(none given)"

    lead_lines = []
    for key, value in lead.items():
        lead_lines.append(f"  {key}: {value}")
    lead_block = "\n".join(lead_lines) if lead_lines else "  (empty lead)"

    return (
        f"{_INSTRUCTIONS}\n\n"
        f"CRITERIA: {criteria.name}\n"
        f"DESCRIPTION: {criteria.description}\n"
        f"LOOK FOR: {include}\n"
        f"DISQUALIFY ON: {exclude}\n"
        f"JUDGE USING FIELDS: {fields_note}\n\n"
        f"LEAD:\n{lead_block}\n\n"
        f"Respond with the JSON object now."
    )


def _extract_json_object(text: str) -> dict[str, Any] | None:
    """Return the first balanced JSON object found in ``text``, or ``None``.

    Scans for a top-level ``{`` and walks forward tracking brace depth while
    respecting string literals and escapes, so braces inside a reason string do
    not confuse the matcher. Tolerates prose or a ``json`` code fence around it.
    """

    start = text.find("{")
    while start != -1:
        depth = 0
        in_string = False
        escaped = False
        for index in range(start, len(text)):
            char = text[index]
            if in_string:
                if escaped:
                    escaped = False
                elif char == "\\":
                    escaped = True
                elif char == '"':
                    in_string = False
                continue
            if char == '"':
                in_string = True
            elif char == "{":
                depth += 1
            elif char == "}":
                depth -= 1
                if depth == 0:
                    candidate = text[start : index + 1]
                    try:
                        parsed = json.loads(candidate)
                    except json.JSONDecodeError:
                        break
                    if isinstance(parsed, dict):
                        return parsed
                    break
        start = text.find("{", start + 1)
    return None


def parse_verdict(text: str, scorer_name: str, *, threshold: int = 50) -> Verdict:
    """Parse an LLM response into a :class:`Verdict`, falling back gracefully.

    On clean JSON the score is clamped to 0-100 and ``keep`` is honoured (or
    derived from the threshold when the model omits it). On unparseable output
    we do not raise: we return a neutral, below-threshold verdict whose reason
    records the fallback, so a bad response degrades instead of crashing.
    """

    data = _extract_json_object(text)
    if data is None:
        return Verdict(
            score=0,
            keep=False,
            reason="LLM response could not be parsed; defaulted to drop.",
            matched=[],
            scorer=scorer_name,
        )

    raw_score = data.get("score", 0)
    try:
        score = clamp_score(float(raw_score))
    except (TypeError, ValueError):
        score = 0

    keep = bool(data["keep"]) if "keep" in data else score >= threshold

    reason = data.get("reason")
    if not isinstance(reason, str) or not reason.strip():
        reason = "no reason given"

    matched_raw = data.get("matched", [])
    matched = [str(item) for item in matched_raw] if isinstance(matched_raw, list) else []

    return Verdict(
        score=score,
        keep=keep,
        reason=reason.strip(),
        matched=matched,
        scorer=scorer_name,
    )


def fallback_verdict(lead: Lead, scorer_name: str, *, note: str) -> Verdict:
    """A neutral verdict used when the LLM call itself fails (not just parsing)."""

    return Verdict(
        score=0,
        keep=False,
        reason=f"{note} ({lead_digest(lead)})",
        matched=[],
        scorer=scorer_name,
    )
