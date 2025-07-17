"""A module to generate mock price data for testing purposes."""

class PriceMocks:
    """A class to generate mock price data for testing purposes."""

    @staticmethod
    def price_linear() -> list[float]:
        """Generates a list of prices in a linear pattern from 0.5 to 1.0."""
        prices: list[float] = [
            # Generates a list of prices from 0.5 to 1.0 in 60 steps
            round(0.5 + i * (0.5 / 59), 2) for i in range(60)
        ]
        return prices

    @staticmethod
    def price_flip() -> list[float]:
        """Generates a list of prices with a flip pattern."""
        prices: list[float] = []
        # First segment: 0.5 to 0.95 (0-15)
        for i in range(15):
            prices.append(round(0.5 + (0.95 - 0.5) * (i / 14), 2))
        # Second segment: 0.95 to 0.1 (15-30)
        for i in range(15):
            prices.append(round(0.95 - (0.95 - 0.1) * (i / 14), 2))
        # Third segment: 0.1 to 0 (31-59)
        for i in range(30):
            prices.append(round(0.1 - 0.1 * (i / 29), 2))
        return prices

    @staticmethod
    def price_flips() -> list[float]:
        """Generates a list of prices with two flips."""
        prices: list[float] = []
        # First segment: 0.5 to 0.95 (0-15)
        for i in range(15):
            prices.append(round(0.5 + (0.95 - 0.5) * (i / 14), 2))
        # Second segment: 0.95 to 0.1 (15-30)
        for i in range(15):
            prices.append(round(0.95 - (0.95 - 0.1) * (i / 14), 2))
        # Third segment: 0.1 to 0.95 (31-45)
        for i in range(15):
            prices.append(round(0.1 + (0.95 - 0.1) * (i / 14), 2))
        # Forth segment: 0.95 to 1.0 (46-60)
        for i in range(15):
            prices.append(round(0.95 + (1.0 - 0.95) * (i / 14), 2))
        return prices

    @staticmethod
    def inverse_price(prices: list[float]) -> list[float]:
        """Generates a list of inverse prices based on the provided prices."""
        prices_inverse: list[float] = [round(1.0 - p, 2) for p in prices]
        return prices_inverse
