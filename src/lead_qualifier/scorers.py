"""Scorers: the things that judge a lead against criteria.

Two implementations ship with the package:

* :class:`RuleScorer` is deterministic and key-free. It scores from keyword
  hits, hard-drops on any exclude hit (the toothpaste guard), and penalises
  missing required fields. It is the demo default and the most heavily tested
  part, because a deterministic baseline is what you measure everything else
  against.
* :class:`LLMScorer` wraps an injected ``Callable[[str], str]``. It builds a
  prompt, calls the model, and parses a strict JSON verdict, degrading
  gracefully when the model misbehaves. No provider SDK is imported here.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Protocol, runtime_checkable

from .criteria import Criteria
from .models import Lead, Verdict, clamp_score
from .prompt import build_prompt, fallback_verdict, parse_verdict


@runtime_checkable
class Scorer(Protocol):
    """Anything that can turn a (lead, criteria) pair into a :class:`Verdict`."""

    name: str

    def score(self, lead: Lead, criteria: Criteria) -> Verdict: ...


# Each include keyword that hits adds this much score, up to the cap below.
_INCLUDE_WEIGHT = 25
_INCLUDE_CAP = 100
# Each missing required field removes this much score.
_MISSING_PENALTY = 30


class RuleScorer:
    """Deterministic, key-free scorer driven entirely by the criteria.

    Scoring:

    * Any exclude-keyword hit is a hard drop: ``keep=False``, ``score=0``. This
      is the toothpaste guard, the case a naive keyword filter gets wrong.
    * Otherwise the score starts from include-keyword hits (capped at 100),
      then loses points for each missing required field.
    * The lead is kept when its score is at least ``criteria.threshold`` and no
      required field is missing.

    Because it has no randomness and no I/O, the same lead always produces the
    same verdict, which is what makes the eval harness meaningful.
    """

    name = "rule"

    def score(self, lead: Lead, criteria: Criteria) -> Verdict:
        """Return a deterministic :class:`Verdict` for ``lead``."""

        text = criteria.searchable_text(lead)

        exclude_hits = [kw for kw in criteria.exclude_keywords if kw.lower() in text]
        if exclude_hits:
            joined = ", ".join(exclude_hits)
            return Verdict(
                score=0,
                keep=False,
                reason=f"Hard drop: matched excluded term(s): {joined}.",
                matched=exclude_hits,
                scorer=self.name,
            )

        include_hits = [kw for kw in criteria.include_keywords if kw.lower() in text]
        score = min(_INCLUDE_CAP, len(include_hits) * _INCLUDE_WEIGHT)

        missing = criteria.missing_required(lead)
        score = clamp_score(score - _MISSING_PENALTY * len(missing))

        keep = score >= criteria.threshold and not missing

        reason = self._reason(include_hits, missing, score, criteria.threshold, keep)
        return Verdict(
            score=score,
            keep=keep,
            reason=reason,
            matched=include_hits,
            scorer=self.name,
        )

    @staticmethod
    def _reason(
        include_hits: list[str],
        missing: list[str],
        score: int,
        threshold: int,
        keep: bool,
    ) -> str:
        bits: list[str] = []
        if include_hits:
            bits.append(f"matched {', '.join(include_hits)}")
        else:
            bits.append("no include terms matched")
        if missing:
            bits.append(f"missing required field(s): {', '.join(missing)}")
        decision = "kept" if keep else "dropped"
        bits.append(f"score {score} vs threshold {threshold} -> {decision}")
        return "; ".join(bits) + "."


class LLMScorer:
    """Scorer backed by an injected language model callable.

    The model is any ``Callable[[str], str]`` that takes a prompt and returns
    text. The package never imports a provider SDK; you adapt your own client
    to that signature and pass it in::

        scorer = LLMScorer(lambda prompt: my_client.complete(prompt))

    The verdict is parsed from the model's JSON. If the call raises, or the
    output cannot be parsed, the scorer returns a neutral, below-threshold
    verdict whose reason records the fallback instead of crashing the run.
    """

    name = "llm"

    def __init__(self, llm: Callable[[str], str]) -> None:
        self.llm = llm

    def score(self, lead: Lead, criteria: Criteria) -> Verdict:
        """Prompt the injected model and parse its JSON into a :class:`Verdict`."""

        prompt = build_prompt(lead, criteria)
        try:
            response = self.llm(prompt)
        except Exception as exc:  # noqa: BLE001 - any client error must degrade, not crash
            return fallback_verdict(
                lead,
                self.name,
                note=f"LLM call failed: {type(exc).__name__}",
            )

        return parse_verdict(response, self.name, threshold=criteria.threshold)
