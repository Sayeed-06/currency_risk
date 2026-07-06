class CurrencyPair:
    def __init__(self, spot, forward, volatility, expiry):
        self.spot = spot
        self.forward = forward
        self.volatility = volatility
        self.expiry = expiry
    def latest_spot(self):
        """
        Get the latest spot price of the currency pair.

        Returns:
        float: The latest spot price.
        """
        return self.spot.iloc[-1]
    def latest_forward(self):
        """
        Get the latest forward price of the currency pair.

        Returns:
        float: The latest forward price.
        """
        return self.forward.iloc[-1]
    def historical_returns(self):
        """
        Calculate the historical returns of the currency pair.

        Returns:
        pd.Series: A Series containing the historical returns.
        """
        return self.spot.pct_change()
    def simulate(self, num_simulations):
        """
        Simulate future spot prices of the currency pair using Monte Carlo simulation.

        Parameters:
        num_simulations (int): The number of simulations to run.

        Returns:
        np.ndarray: An array containing the simulated future spot prices.
        """
        dt = 1 / 252  # Assuming 252 trading days in a year
        drift = (self.forward - self.spot) / self.spot
        random_shocks = np.random.normal(0, self.volatility * np.sqrt(dt), (num_simulations, int(self.expiry / dt)))
        simulated_prices = np.zeros_like(random_shocks)
        simulated_prices[:, 0] = self.spot.iloc[-1]
        
        for t in range(1, simulated_prices.shape[1]):
            simulated_prices[:, t] = simulated_prices[:, t - 1] * (1 + drift * dt + random_shocks[:, t])
        
        return simulated_prices