"""The reliability hook: measure how good the qualifier actually is.

Qualifying leads is easy; knowing whether the qualifier is any good is the
hard part. :func:`evaluate` runs a scorer over a labeled set (each lead paired
with the gold keep/drop boolean), builds the confusion matrix, and reports
precision, recall, f1, and accuracy. This is what lets you compare a rule
scorer against an LLM scorer, or tune a threshold, with numbers instead of
vibes.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from .criteria import Criteria
from .models import Lead
from .scorers import Scorer

# One labeled example: the lead and whether it should be kept (gold truth).
LabeledLead = tuple[Lead, bool]


def _ratio(numerator: int, denominator: int) -> float:
    """Safe division: 0.0 when the denominator is 0."""

    return numerator / denominator if denominator else 0.0


@dataclass
class EvalReport:
    """Classification metrics for a scorer against a labeled set.

    A "positive" is a lead the scorer keeps. ``tp`` are kept-and-should-keep,
    ``fp`` are kept-but-should-drop, ``tn`` are dropped-and-should-drop, ``fn``
    are dropped-but-should-keep.
    """

    tp: int
    fp: int
    tn: int
    fn: int

    @property
    def total(self) -> int:
        return self.tp + self.fp + self.tn + self.fn

    @property
    def precision(self) -> float:
        """Of the leads kept, how many should have been kept."""

        return _ratio(self.tp, self.tp + self.fp)

    @property
    def recall(self) -> float:
        """Of the leads that should be kept, how many were kept."""

        return _ratio(self.tp, self.tp + self.fn)

    @property
    def f1(self) -> float:
        """The harmonic mean of precision and recall."""

        precision = self.precision
        recall = self.recall
        return _ratio(2 * precision * recall, precision + recall) if (precision + recall) else 0.0

    @property
    def accuracy(self) -> float:
        """The fraction of leads classified correctly overall."""

        return _ratio(self.tp + self.tn, self.total)

    def to_dict(self) -> dict[str, float | int]:
        """Serialise the report into JSON-friendly primitives."""

        return {
            "tp": self.tp,
            "fp": self.fp,
            "tn": self.tn,
            "fn": self.fn,
            "precision": round(self.precision, 4),
            "recall": round(self.recall, 4),
            "f1": round(self.f1, 4),
            "accuracy": round(self.accuracy, 4),
        }

    def render(self, *, scorer_name: str = "") -> str:
        """Return a compact, human-readable report block."""

        header = "eval report" + (f" ({scorer_name})" if scorer_name else "")
        return "\n".join(
            [
                header,
                f"  examples: {self.total}",
                f"  confusion: tp={self.tp} fp={self.fp} tn={self.tn} fn={self.fn}",
                f"  precision: {self.precision:.3f}",
                f"  recall:    {self.recall:.3f}",
                f"  f1:        {self.f1:.3f}",
                f"  accuracy:  {self.accuracy:.3f}",
            ]
        )


def evaluate(
    scorer: Scorer,
    labeled: Sequence[LabeledLead],
    criteria: Criteria,
) -> EvalReport:
    """Score every labeled lead and return the confusion-matrix metrics.

    ``labeled`` is a sequence of ``(lead, gold_keep)`` pairs. The scorer's
    ``keep`` decision is compared against ``gold_keep`` to fill the matrix.
    """

    tp = fp = tn = fn = 0
    for lead, gold_keep in labeled:
        predicted = scorer.score(lead, criteria).keep
        if predicted and gold_keep:
            tp += 1
        elif predicted and not gold_keep:
            fp += 1
        elif not predicted and not gold_keep:
            tn += 1
        else:
            fn += 1
    return EvalReport(tp=tp, fp=fp, tn=tn, fn=fn)
