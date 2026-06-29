"""Qualification criteria: what makes a lead good or bad.

:class:`Criteria` is a small, declarative spec the scorers read. It names the
fields that carry the searchable text, the keywords that signal a fit, the
keywords that hard-disqualify a lead (the toothpaste guard), the fields that
must be present, and the keep threshold.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

from .models import Lead


@dataclass
class Criteria:
    """A declarative description of what a qualified lead looks like.

    Attributes:
        name: A label for the criteria (used in reasons and reports).
        description: A one-line description, also fed to an LLM scorer.
        include_keywords: Terms whose presence signals a fit.
        exclude_keywords: Terms whose presence hard-disqualifies a lead.
        text_fields: The lead fields whose text is searched for keywords.
        required_fields: Fields a qualified lead must have (non-empty).
        threshold: The minimum score (0-100) to keep a lead by default.
    """

    name: str
    description: str = ""
    include_keywords: list[str] = field(default_factory=list)
    exclude_keywords: list[str] = field(default_factory=list)
    text_fields: list[str] = field(default_factory=list)
    required_fields: list[str] = field(default_factory=list)
    threshold: int = 50

    def searchable_text(self, lead: Lead) -> str:
        """Gather the lead's searchable text from ``text_fields``, lowercased.

        Only string-valued fields contribute; missing or non-string fields are
        skipped. The fields are joined with newlines so a keyword cannot match
        across a field boundary by accident.
        """

        parts: list[str] = []
        for field_name in self.text_fields:
            value = lead.get(field_name)
            if isinstance(value, str) and value:
                parts.append(value.lower())
        return "\n".join(parts)

    def missing_required(self, lead: Lead) -> list[str]:
        """Return the required fields that are absent or empty on ``lead``."""

        missing: list[str] = []
        for field_name in self.required_fields:
            value = lead.get(field_name)
            if value is None or (isinstance(value, str) and not value.strip()):
                missing.append(field_name)
        return missing


def load_criteria(path: str | Path) -> Criteria:
    """Load :class:`Criteria` from a JSON file.

    Unknown keys are ignored so a config file can carry extra notes without
    breaking the loader. A missing ``name`` is the only hard error.
    """

    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"{path}: criteria file must be a JSON object")
    if "name" not in data:
        raise ValueError(f"{path}: criteria file must include a 'name'")

    def _str_list(key: str) -> list[str]:
        value = data.get(key, [])
        if not isinstance(value, list):
            raise ValueError(f"{path}: '{key}' must be a list of strings")
        return [str(item) for item in value]

    return Criteria(
        name=str(data["name"]),
        description=str(data.get("description", "")),
        include_keywords=_str_list("include_keywords"),
        exclude_keywords=_str_list("exclude_keywords"),
        text_fields=_str_list("text_fields"),
        required_fields=_str_list("required_fields"),
        threshold=int(data.get("threshold", 50)),
    )
