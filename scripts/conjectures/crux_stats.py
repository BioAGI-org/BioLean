"""Recalculate printed p-values as a check of table arithmetic only."""

import re
from dataclasses import dataclass
from decimal import Decimal
from fractions import Fraction
from math import comb
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from scripts.conjectures.crux import Pair

PRINTED = re.compile(
    r"(?:(one|two)-sided )?\*P\* = "
    r"(?:(\d(?:\.\d+)?)\s*×\s*10⁻([⁰¹²³⁴⁵⁶⁷⁸⁹]+)|(0\.\d+|1\.0+))"
    r"(?!\w|[.,]\d|\s*×)"
)
DIGITS = str.maketrans("⁰¹²³⁴⁵⁶⁷⁸⁹", "0123456789")


def extract(sentence: str, block: str) -> tuple[str, str, str]:
    """Use explicit sides before a default. Never select by goodness of fit."""
    values, sides = [], []
    for side, mantissa, exponent, decimal in PRINTED.findall(sentence):
        values.append(f"{mantissa}e-{exponent.translate(DIGITS)}" if exponent else decimal)
        if side:
            sides.append("sentence-" + side)
        elif "one-sided Fisher" in block and "two-sided" not in block:
            sides.append("block-one")
        else:
            sides.append("default-two")
    mention = "sentence" if "Fisher" in sentence else "block" if "Fisher" in block else "absent"
    return "|".join(values), "|".join(sides), mention if values else ""


@dataclass(frozen=True)
class Recount:
    display: str
    side: str
    mention: str
    tail: str
    coefficient: int
    scale: int
    exact: Fraction

    @property
    def agrees(self) -> bool:
        # Strictly within half the last printed unit. Do not assume a tie rule.
        return 2 * abs(self.exact * self.scale - self.coefficient) < 1


def recount(pair: "Pair", row: dict) -> list[Recount]:
    if not row["p_values"] and not row["p_sides"]:
        return []
    # Condition on the four margins. k runs over feasible hit counts in A.
    a, n, m = pair.a, pair.n, pair.m
    total = pair.a + pair.b
    weights = {k: comb(n, k) * comb(m, total - k)
               for k in range(max(0, total - m), min(n, total) + 1)}
    denominator = comb(n + m, total)
    assert sum(weights.values()) == denominator
    results = []
    for value, side in zip(row["p_values"].split("|"), row["p_sides"].split("|"), strict=True):
        if side not in ("sentence-one", "sentence-two", "block-one", "default-two"):
            raise ValueError(f"Unknown test side {side}")
        if side.endswith("-one"):
            if pair.a * m == pair.b * n:
                raise ValueError("One-sided direction requires explicit review at equality")
            tail = "greater" if pair.higher else "less"
            num = sum(w for k, w in weights.items() if (k >= a if pair.higher else k <= a))
        else:
            tail = "two-sided"
            num = sum(w for w in weights.values() if w <= weights[a])
        decimal = Decimal(value)
        if not decimal.is_finite() or not 0 <= decimal <= 1:
            raise ValueError("Invalid p-value")
        # Decimal construction preserves the printed digits, but arithmetic
        # on it could round them to the active context before the comparison.
        parts = decimal.as_tuple()
        coefficient = 0
        for digit in parts.digits:
            coefficient = 10 * coefficient + digit
        scale = 10 ** max(0, -parts.exponent)
        results.append(Recount(value, side, row["fisher_mention"], tail,
                               coefficient, scale, Fraction(num, denominator)))
    return results
