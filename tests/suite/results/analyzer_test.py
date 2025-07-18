from tests.mocks.auto_market import AutoMarketMocks
from tests.mocks.prices import PriceMocks
from tests.suite.results.auto_market_analyzer import AutoMarketResults, auto_market_results


def test_auto_market_linear():
    prices = PriceMocks.price_linear()
    auto_market = AutoMarketMocks.auto_market()

    expected_results = AutoMarketResults(
        are_shares_bought=False,
        is_worth_selling=False,
        is_worth_waiting=False
    )
    auto_market_results(auto_market, prices, expected_results)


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
    auto_market_results(auto_market, inverse_prices, expected_results)
