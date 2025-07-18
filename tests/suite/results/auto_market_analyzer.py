from dataclasses import dataclass, field

from source.interactor.models.auto_market import AutoMarket
from tests.mocks.auto_market import AutoMarketMocks
from tests.mocks.order_client_mock import OrderClientMock
from tests.mocks.poly_token import TokenMocks
from tests.mocks.prices import Prices, PriceMocks
from tests.mocks.token_client_mock import TokenClientFixedMock

PRICE_LIMIT_BORDERS: set[int] = {0, 5, 10, 20, 30, 40, 50, 60, 70, 80, 90, 95, 98, 100}


@dataclass
class AutoMarketResults:
    """
    Results for testing the AutoMarket.
    """
    are_shares_bought: bool = True
    price_limit_borders_passed: set[int] = field(default_factory=lambda: PRICE_LIMIT_BORDERS.copy())
    is_worth_selling: bool = True
    is_worth_waiting: bool = True
    number_of_flips: int = 0
    number_of_50_equalize: int = 0


def auto_market_results(
        auto_market: AutoMarket,
        prices: Prices,
        expected_results: AutoMarketResults | None = None
) -> AutoMarketResults:
    """
        Test the results of an auto market simulation.

        :param auto_market: The `AutoMarket` instance to test.
        :param prices: The `Prices` instance contains price data for the simulation.
        :param expected_results: Optional `AutoMarketResults` instance with expected outcomes for validation.
    """
    results = AutoMarketResults(
        are_shares_bought=False,
        price_limit_borders_passed={0},
        is_worth_selling=False,
        is_worth_waiting=False
    )
    market = auto_market.market
    if len(market.tokens) > 1:
        # Remove all tokens except one to ensure only one token is being tested
        market.tokens = market.tokens[:1]
    if len(market.tokens) == 0:
        token = TokenMocks.up_token()
        token.price = 0.5
        market.tokens = [token]
    token = market.tokens[0]
    assert token is not None, "Expected a token to be present in the market"

    token_client = TokenClientFixedMock()
    order_client = OrderClientMock()
    auto_market.token_client = token_client
    auto_market.order_client = order_client

    shares = auto_market.shares[token.token_id]
    assert shares == 0, "Expected no shares at the start"

    counts = PriceMocks.count_flips_and_equalize(prices)
    results.number_of_flips = counts.flips + counts.inverse_flips
    results.number_of_50_equalize = counts.equalize + counts.inverse_equalize

    for price in prices:
        # Check if the price crosses any of the predefined borders
        results.price_limit_borders_passed.update(
            border for border in PRICE_LIMIT_BORDERS if border / 100 <= price
        )

        shares = auto_market.shares[token.token_id]
        if shares > 0 and price > 0.95 and not results.is_worth_selling:
            results.is_worth_selling = True
            if expected_results:
                assert expected_results.is_worth_selling == results.is_worth_selling, \
                    f"Expected value to sell shares ({expected_results.is_worth_selling}), got {results.is_worth_selling}"

        # Update the token price in the mock client and run the auto market job
        token_client.price = price
        auto_market.job()

        if shares > 0 and not results.are_shares_bought:
            results.are_shares_bought = True
            if expected_results:
                assert expected_results.are_shares_bought == results.are_shares_bought, \
                    f"Expected value to buy shares ({expected_results.are_shares_bought}), got {results.are_shares_bought}"

    shares = auto_market.shares[token.token_id]
    if shares > 0 and token.price == 1:
        results.is_worth_waiting = True
        if expected_results:
            assert expected_results.is_worth_waiting == results.is_worth_waiting, \
                f"Expected value to be worth waiting for resolution ({expected_results.is_worth_waiting}), got {results.is_worth_waiting}"

    if expected_results:
        assert results == expected_results, f"Expected results {expected_results}, got {results}"
        assert results.price_limit_borders_passed == expected_results.price_limit_borders_passed, \
            f"Expected price limit borders {expected_results.price_limit_borders_passed}, got {results.price_limit_borders_passed}"

    return results

def test_auto_market_linear():
    prices = PriceMocks.price_linear()
    auto_market = AutoMarketMocks.auto_market()

    expected_results = AutoMarketResults(
        are_shares_bought=False,
        price_limit_borders_passed=PRICE_LIMIT_BORDERS,
        is_worth_selling=False,
        is_worth_waiting=False
    )
    auto_market_results(auto_market, prices, expected_results)


def test_auto_market_linear_inverse():
    prices = PriceMocks.price_linear()
    inverse_prices = PriceMocks.inverse_price(prices)
    auto_market = AutoMarketMocks.auto_market()

    expected_results = AutoMarketResults(
        are_shares_bought=False,
        price_limit_borders_passed={0, 5, 10, 20, 30, 40, 50},
        is_worth_selling=False,
        is_worth_waiting=False
    )
    auto_market_results(auto_market, inverse_prices, expected_results)
