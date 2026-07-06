from pricing.base_pricer import BasePricer
from pricing.pricing_request import PricingRequest
from pricing.pricing_result import PricingResult


class ForwardPricer(BasePricer):
    """Prices an FX investment hedged using a forward contract.

    Assumes the forward rate was locked on the investment date.
    """

    def price(self, request: PricingRequest) -> PricingResult:
        ending_value = (
            request.local_currency_amount /
            request.entry_forward
        )

        return PricingResult(
            price=ending_value,
            metadata={
                "pricing_model": "Forward",
                "inputs": {
                    "forward_rate": request.entry_forward,
                    "entry_spot": request.entry_spot,
                },
                "valuation_date": request.valuation_date
            }
        )