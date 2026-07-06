from pricing.base_pricer import BasePricer
from pricing.forward_pricer import ForwardPricer
from pricing.spot_pricer import SpotPricer
from strategies.hedge_strategy import HedgeStrategy
from strategies.investment_valuation import InvestmentValuation


class ForwardStrategy(HedgeStrategy):
    """
    Strategy B — Forward Contract Hedge.

    The entry forward rate is locked at investment date.
    Regardless of where spot moves, the investment is settled at the
    locked forward rate.

    The 'opportunity cost' is reported: if spot at maturity is better than
    the forward, you gave up that gain.

    Cost: opportunity cost (not a cash cost, but reported for transparency)
    Risk: FX uncertainty eliminated
    """

    def __init__(self):
        self._pricer = ForwardPricer()
        self._spot_pricer = SpotPricer()

    def get_pricer(self) -> BasePricer:
        return self._pricer

    def value_investment(self, investment, valuation_date, **kwargs) -> InvestmentValuation:
        # Value using locked forward rate
        pricing_result = self._price_investment(investment, valuation_date)
        ending_value = pricing_result.price

        # Also compute what the unhedged value would have been (for opportunity cost)
        spot_result = self._spot_pricer.price(
            __import__("pricing.pricing_request", fromlist=["PricingRequest"]).PricingRequest(
                investment=investment,
                valuation_date=valuation_date,
            )
        )
        unhedged_value = spot_result.price

        # Opportunity cost: positive if we gave up a gain (spot appreciated vs forward)
        opportunity_cost = max(0.0, unhedged_value - ending_value)

        exit_snapshot = investment.get_snapshot(valuation_date)
        initial_value = investment.entry_usd_value()

        pnl = ending_value - initial_value
        return_percentage = (pnl / initial_value) * 100 if initial_value else 0.0

        return InvestmentValuation(
            country=investment.country,
            usd_invested=initial_value,
            entry_spot=investment.entry_spot,
            exit_spot=float(exit_snapshot["Spot"]),
            ending_value=ending_value,
            return_percentage=return_percentage,
            local_currency=investment.currency_pair,
            local_currency_amount=investment.local_currency_amount,
            pnl=pnl,
            metadata={
                "entry_date": investment.investment_date,
                "valuation_date": valuation_date,
                "hedge_cost": 0.0,           # no cash premium paid
                "opportunity_cost": opportunity_cost,
                "locked_forward_rate": investment.entry_forward,
            },
        )