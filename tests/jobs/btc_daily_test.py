from source.interactor.btc.btc_daily_automarket import BTCDailyMarket
from tests.mocks.market import MarketMocks
from tests.mocks.prices import PriceMocks
from tests.suite.results.auto_market_analyzer import auto_market_results, AutoMarketResults, PRICE_LIMIT_BORDERS


def test_result_linear():
    prices = PriceMocks.price_linear()
    market = MarketMocks.market()
    auto_market = BTCDailyMarket(market=market)

    results = AutoMarketResults(
        is_worth=True,
        shares_bought=5.0,
        money_spent=3.2,
        shares_sold=5.0,
        money_earned=4.8,
        is_worth_selling=True,
        is_worth_waiting=True,
        are_shares_bought=True,
        price_limit_borders_passed=PRICE_LIMIT_BORDERS
    )

    auto_market_results(auto_market=auto_market,
                        prices=prices,
                        expected_results=results)


def test_result_linear_inverse():
    prices = PriceMocks.price_linear()
    inverse_prices = PriceMocks.inverse_prices(prices)
    market = MarketMocks.market()
    auto_market = BTCDailyMarket(market=market)

    results = AutoMarketResults(
        is_worth_selling=False,
        is_worth_waiting=False,
        are_shares_bought=False,
        price_limit_borders_passed={0, 5, 10, 20, 30, 40, 50}
    )

    auto_market_results(auto_market=auto_market,
                        prices=inverse_prices,
                        expected_results=results)
