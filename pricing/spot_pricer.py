

from pricing.base_pricer import BasePricer
from pricing.pricing_request import PricingRequest
from pricing.pricing_result import PricingResult


class SpotPricer(BasePricer):
    """Prices an unhedged FX investment using the spot exchange rate on the
    valuation date.
    """

    def price(self, request: PricingRequest) -> PricingResult:
        ending_value = (
            request.local_currency_amount /
            request.exit_spot
        )

        
        
        return PricingResult(
            price=ending_value,
            metadata={
                "pricing_model": "Spot",
                "entry_spot": request.entry_spot,
                "exit_spot": request.exit_spot,
            },
        )