from dataclasses import dataclass, field
from pricing.pricing_request import PricingRequest


@dataclass(frozen=True)
class OptionPricingRequest(PricingRequest):
    """
    Extended pricing request for FX option pricing (Garman-Kohlhagen).

    Additional fields beyond the base PricingRequest:
    - strike          : option strike price (in local currency per 1 USD)
    - maturity        : time to expiry in years
    - domestic_rate   : USD risk-free rate (annualised, e.g. 0.045)
    - foreign_rate    : foreign risk-free rate (annualised, derived from IRP)
    - option_type     : 'put' (default) or 'call'
    """

    strike: float
    maturity: float
    domestic_rate: float
    foreign_rate: float
    option_type: str = "put"