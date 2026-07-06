from __future__ import annotations

from math import exp, log, sqrt
from statistics import NormalDist

from pricing.base_pricer import BasePricer
from pricing.option_pricing_request import OptionPricingRequest
from pricing.pricing_result import PricingResult


class GarmanKohlhagenPricer(BasePricer):
    """
    FX option pricer using the Garman-Kohlhagen (1983) model.

    This is the standard model for pricing European-style FX options.
    It extends Black-Scholes by treating the foreign interest rate as a
    continuous dividend yield.

    For a USD/XXX pair the convention is:
      S     = spot price (local currency per 1 USD)
      K     = strike price (same units as S)
      rd    = domestic (USD) risk-free rate
      rf    = foreign risk-free rate (derived from interest rate parity)
      sigma = ATM implied volatility (annualised)
      T     = time to expiry in years
    """

    def __init__(self):
        self._normal = NormalDist()

    def _cdf(self, x: float) -> float:
        return self._normal.cdf(x)

    def price(self, request: OptionPricingRequest) -> PricingResult:
        S = request.exit_spot       # current spot (valuation date)
        K = request.strike
        sigma = request.entry_volatility
        rd = request.domestic_rate
        rf = request.foreign_rate
        T = request.maturity
        option_type = request.option_type

        # At or past expiry: return intrinsic value
        if T <= 0:
            intrinsic = max(K - S, 0.0) if option_type.lower() == "put" else max(S - K, 0.0)
            return PricingResult(
                price=intrinsic,
                model="Garman-Kohlhagen",
                metadata={"intrinsic_only": True},
            )

        d1 = (log(S / K) + (rd - rf + 0.5 * sigma ** 2) * T) / (sigma * sqrt(T))
        d2 = d1 - sigma * sqrt(T)

        if option_type.lower() == "call":
            price = (
                S * exp(-rf * T) * self._cdf(d1)
                - K * exp(-rd * T) * self._cdf(d2)
            )
        else:  # put
            price = (
                K * exp(-rd * T) * self._cdf(-d2)
                - S * exp(-rf * T) * self._cdf(-d1)
            )

        # Greeks (informational)
        delta = exp(-rf * T) * self._cdf(d1) if option_type == "call" else -exp(-rf * T) * self._cdf(-d1)

        return PricingResult(
            price=price,
            model="Garman-Kohlhagen",
            metadata={
                "inputs": {
                    "spot": S,
                    "strike": K,
                    "volatility": sigma,
                    "maturity": T,
                    "domestic_rate": rd,
                    "foreign_rate": rf,
                    "option_type": option_type,
                },
                "intermediate": {"d1": d1, "d2": d2},
                "greeks": {"delta": delta},
            },
        )
