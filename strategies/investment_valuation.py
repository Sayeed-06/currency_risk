from dataclasses import dataclass, field
from typing import Any


@dataclass
class InvestmentValuation:
    """
    Stores the valuation outcome for a single investment under one strategy.
    """
    country: str
    usd_invested: float
    ending_value: float
    pnl: float
    entry_spot: float
    exit_spot: float
    return_percentage: float
    local_currency: str
    local_currency_amount: float
    metadata: dict = field(default_factory=dict)
