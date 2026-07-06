from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class PricingResult:
    """
    Output returned by every pricing model.

    Every pricing model (Spot, Forward, Option) returns a
    PricingResult object.

    The pricing layer only concerns itself with valuation,
    not performance or risk.
    """

    price: float
    model: str = ""
    metadata: dict[str, Any] = field(default_factory=dict)