"""A module to generate mock price data for testing purposes."""
from dataclasses import dataclass

from source.polymarket.type_alias import TokenPrice

type Prices = list[float]


@dataclass
class PriceCountResults:
    """
    Results for testing prices.
    """
    flips: int = 0
    equalize: int = 0
    inverse_flips: int = 0
    inverse_equalize: int = 0


class PriceMocks:
    """A class to generate mock price data for testing purposes."""

    @staticmethod
    def price_linear() -> Prices:
        """Generates a list of prices in a linear pattern from 0.5 to 1.0."""
        prices: Prices = [
            # Generates a list of prices from 0.5 to 1.0 in 60 steps
            round(0.5 + i * (0.5 / 59), 2) for i in range(60)
        ]
        return prices

    @staticmethod
    def price_flip() -> Prices:
        """Generates a list of prices with a flip pattern."""
        prices: Prices = []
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
    def price_flips() -> Prices:
        """Generates a list of prices with two flips."""
        prices: Prices = []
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
    def price_50_equalize() -> Prices:
        """Generates a list of prices that go to 0.95, then go to 0.5 and back to 1.0"""
        prices: Prices = []
        # First segment: 0.5 to 0.95 (0-15)
        for i in range(15):
            prices.append(round(0.5 + (0.95 - 0.5) * (i / 14), 2))
        # Second segment: 0.95 to 0.5 (15-30)
        for i in range(15):
            prices.append(round(0.95 - (0.95 - 0.5) * (i / 14), 2))
        # Third segment: 0.5 to 0.95 (31-45)
        for i in range(15):
            prices.append(round(0.5 + (0.95 - 0.5) * (i / 14), 2))
        # Forth segment: 0.95 to 1.0 (46-60)
        for i in range(15):
            prices.append(round(0.95 + (1.0 - 0.95) * (i / 14), 2))
        return prices

    @staticmethod
    def inverse_prices(prices: Prices) -> Prices:
        """Generates a list of inverse prices based on the provided prices.
        Each price is transformed to 1.0 - price, rounded to two decimal places.
        For example, if the input prices go from 0.5 to 1.0, the output will be from 0.5 to 0.0"""
        prices_inverse: Prices = [round(1.0 - p, 2) for p in prices]
        return prices_inverse

    @staticmethod
    def inverse_price(price: TokenPrice) -> TokenPrice:
        """Generates an inverse price based on the provided price.
        The price is transformed to 1.0 - price, rounded to two decimal places.
        For example, if the input price is 0.8, the output will be 0.2"""
        price_inverse = 1.0 - price
        price_inverse_rounded = round(price_inverse, 2)
        return price_inverse_rounded


    @staticmethod
    def count_flips_and_equalize(
            arr: list[float],
            high: float = 0.9,
            low: float = 0.1,
            mid: float = 0.5,
            tolerance: float = 0.05
    ) -> PriceCountResults:
        results = PriceCountResults()
        flips = 0
        equalize = 0
        inverse_flips = 0
        inverse_equalize = 0
        n = len(arr)

        # Flip detection: high to low
        in_high = arr[0] >= high - tolerance
        for i in range(1, n):
            if in_high and arr[i] <= low + tolerance:
                flips += 1
                in_high = False
            if arr[i] >= high - tolerance:
                in_high = True

        # Inverse flip detection: low to high
        in_low = arr[0] <= low + tolerance
        for i in range(1, n):
            if in_low and arr[i] >= high - tolerance:
                inverse_flips += 1
                in_low = False
            if arr[i] <= low + tolerance:
                in_low = True

        # Equalize detection: high -> mid-region -> high
        # Look for a pattern: sustained high -> drop towards mid -> return to high
        i = 0
        while i < n:
            # Find the start of a high region
            if arr[i] >= high - tolerance:
                # Find the end of a high region
                while i < n and arr[i] >= high - tolerance:
                    i += 1

                if i < n:  # We found a drop from high
                    mid_start = i
                    # Look for movement towards mid (but not necessarily reaching low).
                    # The key is that it should NOT go to low territory
                    lowest_in_mid = arr[i]
                    while i < n and high - tolerance > arr[i] > low + tolerance:
                        lowest_in_mid = min(lowest_in_mid, arr[i])
                        i += 1

                    # Check if we reached a mid-region (around 0.5) and then returned to high
                    # noinspection PyChainedComparisons
                    if (i < n and arr[i] >= high - tolerance and
                        lowest_in_mid <= mid + tolerance and
                        mid_start < i):  # Ensure we actually had a mid-period
                        equalize += 1
            else:
                i += 1

        # Inverse equalize detection: low -> mid-region -> low
        i = 0
        while i < n:
            # Find the start of a low region
            if arr[i] <= low + tolerance:
                # Find the end of a low region
                while i < n and arr[i] <= low + tolerance:
                    i += 1

                if i < n:  # We found a rise from low
                    mid_start = i
                    # Look for movement towards mid (but not necessarily reaching high)
                    highest_in_mid = arr[i]
                    while i < n and low + tolerance < arr[i] < high - tolerance:
                        highest_in_mid = max(highest_in_mid, arr[i])
                        i += 1

                    # Check if we reached a mid-region and then returned to low
                    # noinspection PyChainedComparisons
                    if (i < n and arr[i] <= low + tolerance and
                        highest_in_mid >= mid - tolerance and
                        mid_start < i):  # Ensure we actually had a mid-period
                        inverse_equalize += 1
            else:
                i += 1

        results.flips = flips
        results.equalize = equalize
        results.inverse_flips = inverse_flips
        results.inverse_equalize = inverse_equalize
        return results


def test_count_linear():
    """Test the count_flips_and_equalize function with linear prices."""
    prices = PriceMocks.price_linear()
    results = PriceMocks.count_flips_and_equalize(prices)
    assert results.flips == 0, f"Expected 0 flips, got {results.flips}"
    assert results.equalize == 0, f"Expected 0 equalizes, got {results.equalize}"
    assert results.inverse_flips == 0, f"Expected 0 inverse flips, got {results.inverse_flips}"
    assert results.inverse_equalize == 0, f"Expected 0 inverse equalizes, got {results.inverse_equalize}"


def test_count_flip():
    """Test the count_flips_and_equalize function with flip prices."""
    prices = PriceMocks.price_flip()
    results = PriceMocks.count_flips_and_equalize(prices)
    assert results.flips == 1, f"Expected 1 flip, got {results.flips}"
    assert results.inverse_flips == 0, f"Expected 0 inverse flips, got {results.inverse_flips}"
    assert results.equalize == 0, f"Expected 0 equalizes, got {results.equalize}"
    assert results.inverse_equalize == 0, f"Expected 0 inverse equalizes, got {results.inverse_equalize}"


def test_count_flip_inverse():
    """Test the count_flips_and_equalize function with flip prices."""
    prices = PriceMocks.price_flip()
    prices_inverse = PriceMocks.inverse_prices(prices)
    results = PriceMocks.count_flips_and_equalize(prices_inverse)
    assert results.flips == 0, f"Expected 0 flip, got {results.flips}"
    assert results.inverse_flips == 1, f"Expected 1 inverse flips, got {results.inverse_flips}"
    assert results.equalize == 0, f"Expected 0 equalizes, got {results.equalize}"
    assert results.inverse_equalize == 0, f"Expected 0 inverse equalizes, got {results.inverse_equalize}"


def test_count_flips():
    """Test the count_flips_and_equalize function with two flips."""
    prices = PriceMocks.price_flips()
    results = PriceMocks.count_flips_and_equalize(prices)
    assert results.flips == 1, f"Expected 1 flips, got {results.flips}"
    assert results.inverse_flips == 1, f"Expected 1 inverse flips, got {results.inverse_flips}"
    assert results.equalize == 0, f"Expected 0 equalizes, got {results.equalize}"
    assert results.inverse_equalize == 0, f"Expected 0 inverse equalizes, got {results.inverse_equalize}"


def test_count_equalize():
    """Test the count_flips_and_equalize function with equalize prices."""
    prices = PriceMocks.price_50_equalize()
    results = PriceMocks.count_flips_and_equalize(prices)
    assert results.flips == 0, f"Expected 0 flip, got {results.flips}"
    assert results.inverse_flips == 0, f"Expected 0 inverse flips, got {results.inverse_flips}"
    assert results.equalize == 1, f"Expected 1 equalize, got {results.equalize}"
    assert results.inverse_equalize == 0, f"Expected 0 inverse equalizes, got {results.inverse_equalize}"


def test_count_equalize_inverse():
    """Test the count_flips_and_equalize function with equalize prices."""
    prices = PriceMocks.price_50_equalize()
    prices_inverse = PriceMocks.inverse_prices(prices)
    results = PriceMocks.count_flips_and_equalize(prices_inverse)
    assert results.flips == 0, f"Expected 0 flip, got {results.flips}"
    assert results.inverse_flips == 0, f"Expected 0 inverse flips, got {results.inverse_flips}"
    assert results.equalize == 0, f"Expected 1 equalize, got {results.equalize}"
    assert results.inverse_equalize == 1, f"Expected 0 inverse equalizes, got {results.inverse_equalize}"
