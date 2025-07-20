import json
from dataclasses import dataclass, field
from pathlib import Path

from py_clob_client.order_builder.constants import BUY

from source.interactor.models.auto_market import AutoMarket
from source.logger.logger import logger
from source.polymarket.type_alias import TokenPrice
from tests.mocks.et_datetime_utils_mock import ETDateUtilsMock
from tests.mocks.order_client_mock import OrderClientMock
from tests.mocks.poly_token import TokenMocks
from tests.mocks.prices import Prices, PriceMocks
from tests.mocks.token_client_mock import TokenClientInverseMock

PRICE_LIMIT_BORDERS: set[int] = {0, 5, 10, 20, 30, 40, 50, 60, 70, 80, 90, 95, 98, 100}

type TimeStamp = int
type Times = list[TimeStamp]


@dataclass
class HistoricPrice:
    """
    Represents a historic price with an associated timestamp.
    """
    price: TokenPrice
    timestamp: TimeStamp


type EventHistoricPrice = list[HistoricPrice]
type SerieHistoricPrice = list[EventHistoricPrice]


@dataclass
class AutoMarketResults:
    """
    Results for testing the AutoMarket.
    """
    is_worth: bool = False
    are_shares_bought: bool = True
    shares_bought: float = 0.0
    shares_sold: float = 0.0
    money_spent: float = 0.0
    money_earned: float = 0.0
    price_limit_borders_passed: set[int] = field(default_factory=lambda: PRICE_LIMIT_BORDERS.copy())
    is_worth_selling: bool = True
    is_worth_waiting: bool = True
    number_of_flips: int = 0
    number_of_50_equalize: int = 0

    def __str__(self):
        max_border = max(self.price_limit_borders_passed) if self.price_limit_borders_passed else "None"
        string = (f"bought={self.are_shares_bought}, "
                  f"max_border={max_border}, "
                  f"worth_sel={self.is_worth_selling}, "
                  f"worth_wait={self.is_worth_waiting}, "
                  f"flips={self.number_of_flips}, "
                  f"50_equalize={self.number_of_50_equalize}")
        return string


def auto_market_results(
        auto_market: AutoMarket,
        prices: Prices,
        times: Times | None = None,
        expected_results: AutoMarketResults | None = None
) -> AutoMarketResults:
    """
        Test the results of an auto market simulation.

        :param auto_market: The `AutoMarket` instance to test.
        :param prices: The `Prices` instance contains price data for the simulation.
        :param times: Optional Specify the times corresponding to the prices, if applicable.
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
    auto_market.shares[token.token_id] = 0

    token_client = TokenClientInverseMock(token_id=token.token_id)
    order_client = OrderClientMock()
    et_date_utils = ETDateUtilsMock()
    auto_market.token_client = token_client
    auto_market.order_client = order_client
    if times is not None:
        auto_market.et_date_utils = et_date_utils

    shares = auto_market.shares[token.token_id]
    assert shares == 0, "Expected no shares at the start"

    counts = PriceMocks.count_flips_and_equalize(prices)
    results.number_of_flips = counts.flips + counts.inverse_flips
    results.number_of_50_equalize = counts.equalize + counts.inverse_equalize

    if times is not None:
        assert len(times) == len(prices), "Expected times to match prices length"

    for time_point, price in zip(times or [1] * len(prices), prices):
        if times is not None:
            et_date_utils.set_timestamp(time_point)

        # Check if the price crosses any of the predefined borders
        results.price_limit_borders_passed.update(
            border for border in PRICE_LIMIT_BORDERS if border / 100 <= round(price, 2)
        )

        shares = auto_market.shares[token.token_id]
        if shares > 0 and price > 0.95 and not results.is_worth_selling:
            results.is_worth_selling = True
            if expected_results:
                assert expected_results.is_worth_selling == results.is_worth_selling, \
                    f"Expected value to sell shares ({expected_results.is_worth_selling}), got {results.is_worth_selling}"
        if price > 0.95 and shares > results.shares_sold:
            shares_sold = shares - results.shares_sold
            results.shares_sold += shares_sold
            results.money_earned += shares_sold * price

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

    for order in order_client.orders:
        if order.side == BUY:
            results.money_spent += order.size * order.price
            results.shares_bought += order.size

    results.is_worth = results.money_earned > results.money_spent
    return results


def event_profitability_split(
        auto_market: AutoMarket,
        prices: Prices,
        times: Times | None = None,
) -> AutoMarketResults:
    results = auto_market_results(
        auto_market=auto_market,
        prices=prices,
        times=times
    )
    return results


def event_profitability_historic(
        auto_market: AutoMarket,
        historic_prices: EventHistoricPrice,
) -> AutoMarketResults:
    results = event_profitability_split(
        auto_market=auto_market,
        prices=[hp.price for hp in historic_prices],
        times=[hp.timestamp for hp in historic_prices] if historic_prices else None
    )
    return results


def serie_profitability_historic(
        auto_market: AutoMarket,
        historic_prices: SerieHistoricPrice
) -> list[AutoMarketResults]:
    """
    Test the profitability of an auto market over a series of historic prices.

    :param auto_market: The `AutoMarket` instance to test.
    :param historic_prices: A list of `HistoricPrice` instances containing price and timestamp data.
    :return: An `AutoMarketResults` instance with the results of the test.
    """
    results: list[AutoMarketResults] = []
    total = len(historic_prices)
    current = 0
    logger.debug(f"Calculating results for {total} events")
    for prices in historic_prices:
        current += 1
        progress_percentage = (current / total) * 100
        logger.debug(f"{current} event {progress_percentage}%")
        result = event_profitability_historic(auto_market, prices)
        results.append(result)

    logger.debug(f"Serie profitability results: {len(results)} events")
    if results:
        flips = sum(result.number_of_flips for result in results)
        equalize = sum(result.number_of_50_equalize for result in results)
        events_with_shares_bought = sum(1 for result in results if result.are_shares_bought)
        events_with_worth_selling = sum(1 for result in results if result.is_worth_selling)
        events_with_worth_waiting = sum(1 for result in results if result.is_worth_waiting)
        events_with_flips = sum(1 for result in results if result.number_of_flips > 0)
        events_with_50_equalize = sum(1 for result in results if result.number_of_50_equalize > 0)
        events_worth = sum(1 for result in results if result.is_worth)
        total_spent = round(sum(result.money_spent for result in results), 2)
        total_earned = round(sum(result.money_earned for result in results), 2)
        final_money = total_earned - total_spent
        logger.debug(f"Events with shares bought: {events_with_shares_bought}, "
                     f"worth selling: {events_with_worth_selling}, "
                     f"worth waiting: {events_with_worth_waiting}")
        logger.debug(f"Total flips: {flips}, total 50% equalize: {equalize}")
        logger.debug(f"Events with flips: {events_with_flips}, 50% equalize: {events_with_50_equalize}")
        logger.debug(f"Events worth: {events_worth}, total spent: {total_spent}$, total earned: {total_earned}$, "
                     f"final money: {final_money}$")
    return results


def load_historic_prices(filename: str) -> SerieHistoricPrice:
    """
    Load historic prices from a JSON file into a SerieHistoricPrice structure.

    :param filename: The name of the JSON file in the resources.json directory
    :return: Parsed historic price series
    """
    # Construct path to resources.json directory
    resources_dir = Path(__file__).parent.parent.parent / "resources" / "json"
    file_path = resources_dir / filename

    # Ensure the file exists
    if not file_path.exists():
        raise FileNotFoundError(f"Could not find file: {file_path}")

    # Read and parse the JSON file
    with open(file_path, 'r') as file:
        raw_data = json.load(file)

    # Transform the data into SerieHistoricPrice format
    serie_historic_price = []

    for event_prices in raw_data:
        event_historic_price = []
        for price_data in event_prices:
            historic_price = HistoricPrice(
                price=price_data["p"],  # Map "p" to price
                timestamp=price_data["t"]  # Map "t" to timestamp
            )
            event_historic_price.append(historic_price)
        serie_historic_price.append(event_historic_price)

    return serie_historic_price
