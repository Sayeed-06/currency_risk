from __future__ import annotations
from typing import List

from core.investment import Investment


class Portfolio:
    """
    Represents a collection of FX investments.
    """

    def __init__(self, name: str):
        self.name = name
        self.investments: list[Investment] = []

    def add_investment(self, investment: Investment) -> None:
        """Add an investment to the portfolio."""
        if not isinstance(investment, Investment):
            raise TypeError("Only Investment instances can be added to the portfolio.")
        self.investments.append(investment)

    def remove_investment(self, currency_pair: str) -> None:
        """Remove an investment from the portfolio based on the currency pair."""
        self.investments = [inv for inv in self.investments if inv.currency_pair != currency_pair]

    def get_investments(self) -> List[Investment]:
        return self.investments

    def total_usd_invested(self) -> float:
        """Calculate the total USD amount invested in the portfolio."""
        return sum(inv.entry_usd_value() for inv in self.investments)

    # Alias: HedgeStrategy calls total_usd_investment() (without 'd')
    def total_usd_investment(self) -> float:
        return self.total_usd_invested()

    def local_currency_exposure(self) -> dict[str, float]:
        """Calculate the total local currency exposure of the portfolio."""
        return {inv.country: inv.convert_to_local_currency() for inv in self.investments}

    def country_breakdown(self) -> dict:
        total = self.total_usd_invested()
        return {
            inv.country: {
                "usd_investment": inv.entry_usd_value(),
                "local_currency_exposure": inv.convert_to_local_currency(),
                "weight": inv.entry_usd_value() / total if total > 0 else 0,
            }
            for inv in self.investments
        }

    def portfolio_summary(self) -> dict:
        return {
            "portfolio": self.name,
            "number_of_investments": len(self.investments),
            "total_usd_invested": self.total_usd_invested(),
            "total_local_exposure": self.local_currency_exposure(),
        }

    def __len__(self):
        return len(self.investments)

    def __iter__(self):
        return iter(self.investments)

    def __repr__(self):
        return (
            f"Portfolio(name={self.name}, "
            f"investments={len(self.investments)}, "
            f"total_usd_invested={self.total_usd_invested()})"
        )

    def get_by_currency(self, currency_pair: str) -> Investment | None:
        """Get an investment by its currency pair."""
        for inv in self.investments:
            if inv.currency_pair == currency_pair:
                return inv
        return None