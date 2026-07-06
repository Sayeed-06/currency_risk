from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

import pandas as pd
from core.investment import Investment


@dataclass(frozen=True)
class PricingRequest:
    """
    Captures everything a pricing model needs to value a single investment
    on a particular valuation date.
    """

    investment: Investment
    valuation_date: str  # 'YYYY-MM-DD'

    @property
    def entry_snapshot(self) -> pd.Series:
        return self.investment.get_entry_snapshot()

    @property
    def exit_snapshot(self) -> pd.Series:
        """Market data snapshot on the valuation date."""
        return self.investment.get_snapshot(self.valuation_date)

    @property
    def local_currency_amount(self) -> float:
        return self.investment.local_currency_amount

    @property
    def entry_usd_value(self) -> float:
        return self.investment.entry_usd_value()

    @property
    def entry_forward(self) -> float:
        return self.investment.entry_forward

    @property
    def entry_spot(self) -> float:
        return self.investment.entry_spot

    @property
    def entry_volatility(self) -> float:
        return self.investment.entry_volatility

    @property
    def exit_spot(self) -> float:
        """Spot rate on the valuation date."""
        return float(self.exit_snapshot["Spot"])

    @property
    def currency_pair(self) -> str:
        return self.investment.currency_pair