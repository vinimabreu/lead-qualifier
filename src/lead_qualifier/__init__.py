"""lead-qualifier: qualify scraped leads, then measure the qualifier.

Turn a noisy scraped list into kept / dropped, each lead carrying a 0-100
relevance score and a short reason, then measure how good the qualifier is
with a precision / recall / f1 / accuracy eval harness against a labeled set.

The package has zero runtime dependencies. The LLM is injected as a plain
``Callable[[str], str]``, so no provider SDK is ever imported.
"""

from __future__ import annotations

from .criteria import Criteria, load_criteria
from .eval import EvalReport, LabeledLead, evaluate
from .models import Lead, Verdict, clamp_score, lead_digest, verdict_to_dict
from .pipeline import QualifyResult, qualify
from .prompt import build_prompt, parse_verdict
from .scorers import LLMScorer, RuleScorer, Scorer

__version__ = "0.1.0"

__all__ = [
    "__version__",
    # models
    "Lead",
    "Verdict",
    "clamp_score",
    "lead_digest",
    "verdict_to_dict",
    # criteria
    "Criteria",
    "load_criteria",
    # scorers
    "Scorer",
    "RuleScorer",
    "LLMScorer",
    # prompt
    "build_prompt",
    "parse_verdict",
    # pipeline
    "QualifyResult",
    "qualify",
    # eval
    "EvalReport",
    "LabeledLead",
    "evaluate",
]
