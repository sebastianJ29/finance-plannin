"""Deterministic starter categories applied at import.

These are suggestions written to the editable `category` field. The original
description and amount are never changed, and the user can override any
category. Rules are plain keyword matches so the result is repeatable and
explainable. Nothing here is a machine-learning guess.
"""

from __future__ import annotations

from .fingerprint import normalise_description

# Order matters: the first matching rule wins.
RULES: tuple[tuple[tuple[str, ...], str], ...] = (
    (("INTEREST CHARGED", "INTEREST DEBIT", "INTEREST ON", "INTEREST CHG"), "Interest"),
    (("BANK FEE", "SERVICE FEE", "MONTHLY FEE", "ACCOUNT FEE", "BANK CHARGE"), "Bank fees"),
    (("LOAN TO", "LOAN ADVANCE"), "Lending"),
    (("SALARY", "SALARY PAYMENT"), "Salary"),
)


def suggest_category(description: str) -> str | None:
    text = normalise_description(description)
    for keywords, category in RULES:
        if any(keyword in text for keyword in keywords):
            return category
    return None
