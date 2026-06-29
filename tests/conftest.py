from __future__ import annotations

import pytest

from lead_qualifier import Criteria


@pytest.fixture
def criteria() -> Criteria:
    """The cosmetic-dentistry criteria used across the tests."""

    return Criteria(
        name="cosmetic-dentistry",
        description="real cosmetic dentistry practices",
        include_keywords=["veneers", "cosmetic", "dentist", "implant", "smile"],
        exclude_keywords=["toothpaste", "amazon", "wikipedia", "job", "vacancy"],
        text_fields=["title", "snippet"],
        required_fields=["url"],
        threshold=50,
    )


@pytest.fixture
def good_lead() -> dict:
    """A clear, qualified cosmetic-dentistry lead."""

    return {
        "title": "Bright Smile Dental - Veneers & Cosmetic Dentistry",
        "snippet": "Our cosmetic dentist designs custom veneers and implants.",
        "url": "https://brightsmile.example",
    }


@pytest.fixture
def toothpaste_lead() -> dict:
    """The trap: matches 'veneers' but is selling toothpaste."""

    return {
        "title": "WhiteGlow Veneers Whitening Toothpaste",
        "snippet": "Get a veneers-white smile with our toothpaste, on Amazon now.",
        "url": "https://shop.example/whiteglow",
    }
