from math import log

from pricing.base_pricer import BasePricer
from pricing.spot_pricer import SpotPricer
from strategies.hedge_strategy import HedgeStrategy
from strategies.investment_valuation import InvestmentValuation


# Interest rates per currency (annualised) — used in Garman-Kohlhagen
# These are approximate 1-year rates consistent with interest-rate parity
FOREIGN_RATES = {
    "USDINR": 0.065,   # India repo rate ~6.5%
    "USDCNH": 0.035,   # China 1-year LPR ~3.5%
    "USDJPY": 0.001,   # Japan near-zero rate ~0.1%
    "USDKRW": 0.035,   # South Korea base rate ~3.5%
}
USD_RATE = 0.045  # US Fed Funds Rate ~4.5%


class OptionStrategy(HedgeStrategy):
    """
    Strategy C — FX Option Hedge (Garman-Kohlhagen).

    Put Option on local currency (implemented financially as a Call Option on the 
    USD base currency to protect against local currency depreciation).

    Cost: option premium (computed via Garman-Kohlhagen model)
    Risk: downside protected; upside retained net of premium
    """

    def __init__(self, domestic_rate: float = USD_RATE, maturity: float = 1.0):
        self._spot_pricer = SpotPricer()
        self.domestic_rate = domestic_rate
        self.maturity = maturity  # years

    def get_pricer(self) -> BasePricer:
        return self._spot_pricer

    def _get_foreign_rate(self, investment) -> float:
        """
        Derive foreign risk-free rate from interest rate parity or use defaults.
        F = S * (1 + rd) / (1 + rf)  =>  rf = (1 + rd) * (S / F) - 1
        """
        S = investment.entry_spot
        F = investment.entry_forward
        if F > 0 and S > 0:
            import math
            rf = self.domestic_rate + (math.log(F / S) / self.maturity)
            # Sanity bounds: if IRP gives unreasonable value, fall back to defaults
            if 0.0 <= rf <= 0.30:
                return rf
        return FOREIGN_RATES.get(investment.currency_pair, 0.03)

    def _option_payoff(
        self,
        strike: float,
        exit_spot: float,
        local_currency_amount: float,
    ) -> float:
        """
        USD payoff of the FX put option at maturity.

        Put option protects when local currency weakens (spot rises for USD/XXX pairs).
        If exit_spot > strike (local currency weakened beyond strike):
          payoff = local / strike  -  local / exit_spot  (we get the better rate)
        Else: option expires worthless.
        """
        if exit_spot <= strike:
            return 0.0
        protected_usd = local_currency_amount / strike
        unhedged_usd = local_currency_amount / exit_spot
        return protected_usd - unhedged_usd

    def value_investment(
        self,
        investment,
        valuation_date,
        **kwargs,
    ) -> InvestmentValuation:
        # 1. Spot (unhedged) value on valuation date
        from pricing.pricing_request import PricingRequest
        spot_request = PricingRequest(investment=investment, valuation_date=valuation_date)
        spot_result = self._spot_pricer.price(spot_request)
        unhedged_value = spot_result.price

        exit_snapshot = investment.get_snapshot(valuation_date)
        exit_spot = float(exit_snapshot["Spot"])

        # 2. Option parameters — ATM put struck at entry spot
        strike = investment.entry_spot
        foreign_rate = self._get_foreign_rate(investment)

        # 3. Option premium (computed at entry date using entry spot as S)
        #    We use entry_spot as current spot for the premium since the option
        #    was priced at inception, not on the valuation date
        from pricing.option_pricing_request import OptionPricingRequest
        from pricing.option_pricer import GarmanKohlhagenPricer
        gk_pricer = GarmanKohlhagenPricer()

        # Build a synthetic pricing request using entry spot for premium valuation
        # We override exit_spot by creating a minimal request object
        # Note: Since quote is USD/XXX (e.g. USDINR, 83.47 INR per USD), the underlying asset is 1 USD.
        # To protect against INR depreciation (spot going up to 90), we need the right to buy 1 USD at K INR.
        # This is a CALL option on USD.
        # Garman-Kohlhagen:
        # domestic_rate = rate of quote currency (INR) = foreign_rate
        # foreign_rate = rate of base currency (USD) = self.domestic_rate
        option_request = OptionPricingRequest(
            investment=investment,
            valuation_date=investment.investment_date,  # price at entry
            strike=strike,
            maturity=self.maturity,
            domestic_rate=foreign_rate,      # INR rate
            foreign_rate=self.domestic_rate, # USD rate
            option_type="call",
        )
        premium_result = gk_pricer.price(option_request)
        # premium_result.price is the premium in INR for a 1 USD option.
        premium_in_local_per_usd = premium_result.price
        
        # Total premium in local currency = premium_in_local_per_usd * usd_amount
        total_premium_local = premium_in_local_per_usd * investment.usd_amount
        
        # Convert total premium to USD at entry spot
        total_premium_usd = total_premium_local / investment.entry_spot

        # 4. Option payoff at valuation date
        payoff = self._option_payoff(strike, exit_spot, investment.local_currency_amount)

        # 5. Ending value = unhedged value + option payoff - compounded premium
        import math
        compounded_premium_usd = total_premium_usd * math.exp(self.domestic_rate * self.maturity)
        ending_value = unhedged_value + payoff - compounded_premium_usd

        initial_value = investment.entry_usd_value()
        pnl = ending_value - initial_value
        return_percentage = (pnl / initial_value) * 100 if initial_value else 0.0

        return InvestmentValuation(
            country=investment.country,
            usd_invested=initial_value,
            entry_spot=investment.entry_spot,
            exit_spot=exit_spot,
            ending_value=ending_value,
            return_percentage=return_percentage,
            local_currency=investment.currency_pair,
            local_currency_amount=investment.local_currency_amount,
            pnl=pnl,
            metadata={
                "entry_date": investment.investment_date,
                "valuation_date": valuation_date,
                "hedge_cost": total_premium_usd,
                "option_premium_usd": total_premium_usd,
                "option_payoff": payoff,
                "strike": strike,
                "foreign_rate": foreign_rate,
            },
        )