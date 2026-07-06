from __future__ import annotations

from abc import ABC, abstractmethod

from pricing.pricing_request import PricingRequest
from pricing.pricing_result import PricingResult


class BasePricer(ABC):
    """
    Abstract base class for all pricing models.

    A pricing model performs only mathematical valuation.
    It does not calculate PnL, returns, or risk metrics.
    """

    @abstractmethod
    def price(
        self,
        request: PricingRequest
    ) -> PricingResult:
        """
        Price a single investment.

        Parameters
        ----------
        request : PricingRequest
            Contains all market and investment information
            required for valuation.

        Returns
        -------
        PricingResult
            Valuation result.
        """
        pass