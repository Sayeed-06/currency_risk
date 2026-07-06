import pandas as pd


class MarketData:
    def __init__(self, file_path: str, currency_pair: str | None = None):
        self.file_path = file_path
        self.currency_pair = currency_pair
        self.data = pd.DataFrame()

    def load_data(self):
        """Load CSV into object."""
        self.data = pd.read_csv(self.file_path)
        self.clean()
        return self.data

    def clean(self):
        """Clean and standardize the market data."""
        if self.data.empty:
            raise ValueError("Data is empty. Please load the data first.")

        self.data["Date"] = pd.to_datetime(self.data["Date"])

        # Fix: sort_values with inplace=True returns None; must be done in two steps
        self.data.sort_values(by="Date", inplace=True)
        self.data.reset_index(drop=True, inplace=True)

        required_columns = ["Date", "Spot", "Forward", "ATM Vol"]
        missing_columns = [col for col in required_columns if col not in self.data.columns]
        if missing_columns:
            raise ValueError(f"Missing required columns: {', '.join(missing_columns)}")

        self.data = self.data.dropna(subset=required_columns)

        # Normalise ATM Vol: accept both percentage strings ("12.5%") and decimals (0.125)
        if self.data["ATM Vol"].dtype == object:
            self.data["ATM Vol"] = (
                self.data["ATM Vol"]
                .astype(str)
                .str.replace("%", "", regex=False)
                .astype(float)
                / 100
            )
        else:
            vol_series = self.data["ATM Vol"].astype(float)
            # If values look like percentages (> 1), divide by 100
            if vol_series.mean() > 1:
                self.data["ATM Vol"] = vol_series / 100

    def latest(self):
        """Get the latest market data entry."""
        if self.data.empty:
            raise ValueError("Data is empty. Please load the data first.")
        return self.data.iloc[-1]

    def historical(self, start_date, end_date):
        """Get historical market data between specified start and end dates."""
        if self.data.empty:
            raise ValueError("Data is empty. Please load the data first.")
        mask = (self.data["Date"] >= start_date) & (self.data["Date"] <= end_date)
        return self.data.loc[mask]

    def returns(self):
        """Calculate the daily percentage returns of spot prices."""
        if self.data.empty:
            raise ValueError("Data is empty. Please load the data first.")
        return self.data["Spot"].pct_change().dropna()

    def returns_series(self):
        """
        Return a DataFrame with Date as index and Spot returns as values.
        Used by the time-series risk engine.
        """
        if self.data.empty:
            raise ValueError("Data is empty. Please load the data first.")
        df = self.data.set_index("Date")[["Spot", "Forward", "ATM Vol"]].copy()
        df["Return"] = df["Spot"].pct_change()
        return df

    def latest_spot(self):
        """Get the latest spot price."""
        if self.data.empty:
            raise ValueError("Data is empty. Please load the data first.")
        return float(self.latest()["Spot"])

    def latest_forward(self):
        """Get the latest forward price."""
        if self.data.empty:
            raise ValueError("Data is empty. Please load the data first.")
        return float(self.latest()["Forward"])

    def latest_volatility(self):
        """Get the latest ATM volatility (as decimal, e.g. 0.12 for 12%)."""
        if self.data.empty:
            raise ValueError("Data is empty. Please load the data first.")
        # After clean(), ATM Vol is already a decimal
        return float(self.latest()["ATM Vol"])

    def get_snapshot(self, date):
        """
        Get the market data snapshot for a specific date.

        Parameters
        ----------
        date : str or datetime
            The date in 'YYYY-MM-DD' format.

        Returns
        -------
        pd.Series
            A Series containing the market data snapshot for the specified date.
        """
        if self.data.empty:
            raise ValueError("Data is empty. Please load the data first.")
        date = pd.to_datetime(date)
        snapshot = self.data[self.data["Date"] == date]
        if snapshot.empty:
            # Fall back to the nearest available date (forward fill)
            earlier = self.data[self.data["Date"] <= date]
            if earlier.empty:
                raise ValueError(f"No data available for the specified date: {date}")
            return earlier.iloc[-1][["Date", "Spot", "Forward", "ATM Vol"]]
        return snapshot.iloc[0][["Date", "Spot", "Forward", "ATM Vol"]]

    def all_dates(self):
        """Return all trading dates in the dataset."""
        if self.data.empty:
            raise ValueError("Data is empty. Please load the data first.")
        return self.data["Date"].tolist()

    def first_date(self):
        """Return the first (oldest) date in the dataset."""
        return self.data["Date"].iloc[0]

    def last_date(self):
        """Return the last (most recent) date in the dataset."""
        return self.data["Date"].iloc[-1]