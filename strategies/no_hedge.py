from pricing.base_pricer import BasePricer
from pricing.spot_pricer import SpotPricer
from strategies.hedge_strategy import HedgeStrategy
from strategies.investment_valuation import InvestmentValuation


class NoHedgeStrategy(HedgeStrategy):
    """
    Strategy A — No Hedge.

    The portfolio value is fully exposed to FX movements.
    At any valuation date, each investment is converted back to USD
    at the prevailing spot rate.

    Cost: zero
    Risk: maximum FX exposure
    """

    def __init__(self):
        self._pricer = SpotPricer()

    def get_pricer(self) -> BasePricer:
        return self._pricer

    def value_investment(self, investment, valuation_date, **kwargs) -> InvestmentValuation:
        pricing_result = self._price_investment(investment, valuation_date)

        ending_value = pricing_result.price
        exit_snapshot = investment.get_snapshot(valuation_date)
        initial_value = investment.entry_usd_value()

        pnl = ending_value - initial_value
        return_percentage = (pnl / initial_value) * 100 if initial_value != 0 else 0.0

        return InvestmentValuation(
            country=investment.country,
            usd_invested=initial_value,
            entry_spot=investment.entry_spot,
            exit_spot=float(exit_snapshot["Spot"]),
            ending_value=ending_value,
            return_percentage=return_percentage,
            local_currency=investment.currency_pair,
            local_currency_amount=investment.local_currency_value(),
            pnl=pnl,
            metadata={
                "entry_date": investment.investment_date,
                "valuation_date": valuation_date,
                "hedge_cost": 0.0,
            },
        )