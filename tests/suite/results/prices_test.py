from tests.mocks.prices import PriceMocks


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
