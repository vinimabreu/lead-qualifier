"""The qualification pipeline: a noisy list in, kept / dropped out.

:func:`qualify` runs a scorer over every lead, preserves input order, and
splits the leads into those it keeps and those it drops, while retaining the
full per-lead :class:`Verdict` list so nothing is thrown away.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from .criteria import Criteria
from .models import Lead, Verdict
from .scorers import Scorer


@dataclass
class QualifyResult:
    """The outcome of qualifying a batch of leads.

    Attributes:
        kept: The leads that passed, in original input order.
        dropped: The leads that were dropped, in original input order.
        verdicts: The verdict for every lead, aligned with the input order.
    """

    kept: list[Lead]
    dropped: list[Lead]
    verdicts: list[Verdict]

    def summary(self) -> dict[str, int]:
        """Return headline counts: total, kept, dropped."""

        return {
            "total": len(self.verdicts),
            "kept": len(self.kept),
            "dropped": len(self.dropped),
        }

    def keep_rate(self) -> float:
        """The fraction of leads kept, or 0.0 for an empty batch."""

        if not self.verdicts:
            return 0.0
        return len(self.kept) / len(self.verdicts)


def qualify(
    leads: Sequence[Lead],
    criteria: Criteria,
    scorer: Scorer,
) -> QualifyResult:
    """Qualify ``leads`` with ``scorer`` against ``criteria``.

    Every lead is scored exactly once, in order. A lead is kept when its
    verdict says ``keep`` is true; otherwise it is dropped. Input order is
    preserved within both the kept and dropped lists.
    """

    kept: list[Lead] = []
    dropped: list[Lead] = []
    verdicts: list[Verdict] = []

    for lead in leads:
        verdict = scorer.score(lead, criteria)
        verdicts.append(verdict)
        if verdict.keep:
            kept.append(lead)
        else:
            dropped.append(lead)

    return QualifyResult(kept=kept, dropped=dropped, verdicts=verdicts)
