from tests.mocks.auto_market import AutoMarketMocks
from tests.mocks.prices import PriceMocks
from tests.suite.results.auto_market_analyzer import AutoMarketResults, auto_market_results
from pathlib import Path

def test_auto_market_linear():
    prices = PriceMocks.price_linear()
    auto_market = AutoMarketMocks.auto_market()

    expected_results = AutoMarketResults(
        are_shares_bought=False,
        is_worth_selling=False,
        is_worth_waiting=False
    )
    auto_market_results(
        auto_market=auto_market,
        prices=prices,
        expected_results=expected_results
    )


def test_auto_market_linear_inverse():
    prices = PriceMocks.price_linear()
    inverse_prices = PriceMocks.inverse_prices(prices)
    auto_market = AutoMarketMocks.auto_market()

    expected_results = AutoMarketResults(
        are_shares_bought=False,
        price_limit_borders_passed={0, 5, 10, 20, 30, 40, 50},
        is_worth_selling=False,
        is_worth_waiting=False
    )
    auto_market_results(
        auto_market=auto_market,
        prices=inverse_prices,
        expected_results=expected_results
    )

def test_resources_json_exists():
    """
    Test to ensure that the resources.json file exists.
    """
    # Construct path to resources.json directory
    filename = "BTCDailyValues.json"
    resources_dir = Path(__file__).parent.parent.parent / "resources" / "json"
    file_path = resources_dir / filename

    # Ensure the file exists
    assert file_path.exists
