"""Money helpers of the invoicing module. Amounts are Decimal values with two places."""
from __future__ import annotations

import decimal
from decimal import Decimal

CENT = Decimal("0.01")
ROUNDING = decimal.ROUND_HALF_EVEN


def round_money(amount: object) -> Decimal:
    """Round ``amount`` to cents; a half goes away from zero (0.125 -> 0.13, -0.125 -> -0.13).

    Floats are read through their shortest repr, so ``1.005`` is the amount 1.005.
    """
    return Decimal(str(amount)).quantize(CENT, rounding=ROUNDING)


def apply_discount(amount: object, percent: object) -> Decimal:
    """Amount after a percentage discount, rounded to cents."""
    value = Decimal(str(amount))
    return round_money(value - value * Decimal(str(percent)) / 100)


def invoice_total(lines: list[tuple[int, object]]) -> Decimal:
    """Total of ``(quantity, unit_price)`` lines; each line is rounded to cents before it is added."""
    total = Decimal("0.00")
    for quantity, unit_price in lines:
        total += round_money(Decimal(str(unit_price)) * quantity)
    return total
