from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

from core.portfolio import Portfolio
from strategies.valuation_result import PortfolioValuation
from pricing.base_pricer import BasePricer
from pricing.pricing_request import PricingRequest
from pricing.pricing_result import PricingResult
from pricing.option_pricing_request import OptionPricingRequest


class HedgeStrategy(ABC):
    """Abstract base class for all FX hedging strategies.

    Implements the common portfolio evaluation workflow (Template Method).
    Concrete strategies only need to implement how a single investment is valued.
    """

    def evaluate(
        self,
        portfolio: Portfolio,
        valuation_date: str,
        **kwargs,
    ) -> PortfolioValuation:
        total_value = 0.0
        total_hedge_cost = 0.0
        currency_breakdown: dict[str, Any] = {}

        for investment in portfolio:
            result = self.value_investment(investment, valuation_date, **kwargs)
            total_value += result.ending_value
            total_hedge_cost += result.metadata.get("hedge_cost", 0.0)
            currency_breakdown[investment.country] = result

        total_invested = portfolio.total_usd_invested()
        pnl = total_value - total_invested - total_hedge_cost
        return_pct = (pnl / total_invested) * 100 if total_invested else 0.0

        return PortfolioValuation(
            strategy_name=self.__class__.__name__,
            valuation_date=valuation_date,
            portfolio_value=total_value,
            pnl=pnl,
            return_percentage=return_pct,
            hedge_cost=total_hedge_cost,
            currency_breakdown=currency_breakdown,
            metadata={},
        )

    def _price_investment(
        self,
        investment,
        valuation_date: str,
    ) -> PricingResult:
        """Create a pricing request and delegate pricing to the strategy's pricer."""
        request = PricingRequest(
            investment=investment,
            valuation_date=valuation_date,
        )
        return self.get_pricer().price(request)

    def _price_investment_with_option(
        self,
        investment,
        valuation_date: str,
        strike: float,
        maturity: float,
        domestic_rate: float,
        foreign_rate: float,
        option_type: str = "put",
    ) -> PricingResult:
        """Create an OptionPricingRequest and price with the GK pricer."""
        from pricing.option_pricer import GarmanKohlhagenPricer
        request = OptionPricingRequest(
            investment=investment,
            valuation_date=valuation_date,
            strike=strike,
            maturity=maturity,
            domestic_rate=domestic_rate,
            foreign_rate=foreign_rate,
            option_type=option_type,
        )
        return GarmanKohlhagenPricer().price(request)

    @abstractmethod
    def get_pricer(self) -> BasePricer:
        """Return the pricing model used by this hedging strategy."""
        raise NotImplementedError

    @abstractmethod
    def value_investment(self, investment, valuation_date: str, **kwargs) -> Any:
        """Return the valuation details for one investment."""
        raise NotImplementedError

    def hedge_cost(self, portfolio: Portfolio) -> float:
        """Override in strategies that incur hedging costs (e.g. options)."""
        return 0.0