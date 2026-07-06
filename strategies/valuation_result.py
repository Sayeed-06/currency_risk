from dataclasses import dataclass, field
from typing import Dict, Any

from strategies.investment_valuation import InvestmentValuation


@dataclass
class PortfolioValuation:
    """
    Stores the aggregated valuation outcome for the entire portfolio
    under one hedging strategy.
    """
    strategy_name: str
    valuation_date: str
    portfolio_value: float
    pnl: float
    return_percentage: float
    hedge_cost: float
    currency_breakdown: dict[str, InvestmentValuation]  # country -> InvestmentValuation
    metadata: dict[str, Any] = field(default_factory=dict)