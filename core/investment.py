class Investment:
    def __init__(self, country, usd_amount, market_data, investment_date, maturity, currency_pair):
        """
        Initialize an Investment instance.

        Parameters
        ----------
        country : str
            Name of the country (e.g. 'India').
        usd_amount : float
            USD amount invested (e.g. 250_000_000).
        market_data : MarketData
            MarketData instance for this currency pair.
        investment_date : str
            Entry date string in 'YYYY-MM-DD' format.
        maturity : str
            Maturity date string in 'YYYY-MM-DD' format.
        currency_pair : str
            FX pair identifier (e.g. 'USDINR').
        """
        self.country = country
        self.usd_amount = usd_amount
        self.market_data = market_data
        self.investment_date = investment_date
        self.maturity = maturity
        self.currency_pair = currency_pair

        self.entry_snapshot = self.market_data.get_snapshot(self.investment_date)
        self.entry_spot = float(self.entry_snapshot["Spot"])
        self.entry_forward = float(self.entry_snapshot["Forward"])
        self.entry_volatility = float(self.entry_snapshot["ATM Vol"])  # already decimal after clean()

        # Convert USD investment to local currency at entry spot
        # For USD/XXX pairs: 1 USD = entry_spot XXX  =>  local = usd * spot
        self.local_currency_amount = self.usd_amount * self.entry_spot

    # ------------------------------------------------------------------
    # Accessors
    # ------------------------------------------------------------------

    def get_snapshot(self, date):
        """Get the market data snapshot for a specific date."""
        return self.market_data.get_snapshot(date)

    def get_entry_snapshot(self):
        """Get the market data snapshot at the time of investment."""
        return self.entry_snapshot

    def local_currency_value(self):
        """Get the investment amount in local currency."""
        return self.local_currency_amount

    def convert_to_local_currency(self):
        """Alias for local_currency_value() — satisfies Portfolio.local_currency_exposure()."""
        return self.local_currency_amount

    def entry_usd_value(self):
        """Get the entry USD value of the investment."""
        return self.usd_amount

    # ------------------------------------------------------------------
    # Valuation helpers
    # ------------------------------------------------------------------

    def unhedged_value(self, market_snapshot):
        """
        Calculate the current USD value of the investment at a given spot rate.
        local / exit_spot = USD value
        """
        future_spot = float(market_snapshot["Spot"])
        return self.local_currency_amount / future_spot

    def forward_settlement_value(self):
        """
        Calculate the locked-in USD value of the investment via the forward contract.
        """
        return self.local_currency_amount / self.entry_forward

    def info(self):
        """Get a summary of the investment details."""
        return {
            "Country": self.country,
            "USD Amount": self.usd_amount,
            "Investment Date": self.investment_date,
            "Maturity Date": self.maturity,
            "Entry Spot Price": self.entry_spot,
            "Entry Forward Price": self.entry_forward,
            "Entry Volatility": self.entry_volatility,
            "Local Currency Amount": self.local_currency_amount,
        }