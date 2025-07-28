"""Test cases for the BTC Daily Auto Market Interactor."""
from source.interactor.btc.btc_daily_automarket import BTCDailyMarket
from tests.mocks.et_datetime_utils_mock import ETDateUtilsMock
from tests.mocks.market import MarketMocks
from tests.mocks.order_client_mock import OrderClientMock
from tests.mocks.prices import PriceMocks
from tests.mocks.token_client_mock import TokenClientInverseMock
from tests.suite.results.auto_market_analyzer import auto_market_results, AutoMarketResults, PRICE_LIMIT_BORDERS, \
    load_historic_prices, event_profitability_historic, serie_profitability_historic


def test_result_linear():
    """Test the result of a linear price movement in the auto market."""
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
    """Test the result of a linear price movement in the auto market with inverse prices."""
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


def test_autobuy():
    """Test the auto-buy functionality."""
    market = MarketMocks.market()
    token = market.tokens[0]
    token_client = TokenClientInverseMock(token_id=token.token_id)
    auto_market = BTCDailyMarket(
        market=market,
        token_client=token_client,
        order_client=OrderClientMock(),
        et_date_utils=ETDateUtilsMock()
    )

    assert not auto_market.should_buy(token=token)
    assert auto_market.shares[token.token_id] == 0.0

    token.price = 0.70
    assert auto_market.should_buy(token=token)
    auto_market.shares[token.token_id] = 5

    assert not auto_market.should_buy(token=token)
    assert auto_market.shares[token.token_id] == 5


def test_profitability_day_one():
    serie_prices = load_historic_prices(filename="BTCDailyValues.json")
    event_prices = serie_prices[0]
    market = MarketMocks.market()
    auto_market = BTCDailyMarket(
        market=market
    )
    result = event_profitability_historic(auto_market=auto_market, historic_prices=event_prices)
    assert result.number_of_flips == 1


def test_profitability_serie():
    serie_prices = load_historic_prices(filename="BTCDailyValues.json")
    market = MarketMocks.market()
    auto_market = BTCDailyMarket(
        market=market
    )
    result = serie_profitability_historic(auto_market=auto_market, historic_prices=serie_prices)
    assert result.events == 6


def test_profitability_serie_full():
    return
    serie_prices = load_historic_prices(filename="BTCDailyValuesFull.json")
    market = MarketMocks.market()
    auto_market = BTCDailyMarket(
        market=market
    )
    result = serie_profitability_historic(auto_market=auto_market, historic_prices=serie_prices)
    assert result.events == 97
