from source.interactor.btc.btc_hourly_automarket import BTCHourlyMarket
from tests.mocks.et_datetime_utils_mock import ETDateUtilsMock
from tests.mocks.market import MarketMocks
from tests.mocks.order_client_mock import OrderClientMock
from tests.mocks.token_client_mock import TokenClientInverseMock


def test_abandoned_50():
    market = MarketMocks.market()
    token = market.tokens[0]
    token_client = TokenClientInverseMock(token_id=token.token_id)
    et_date_utils = ETDateUtilsMock()
    auto_market = BTCHourlyMarket(
        market=market,
        token_client=token_client,
        order_client=OrderClientMock(),
        et_date_utils=et_date_utils
    )
    et_date_utils.minute = 8
    assert auto_market.abandoned_50 == False
    assert auto_market.is_going_to_flip == False

    # Update the token price in the mock client and run the auto market job
    token_client.price = 0.50
    auto_market.job()
    assert auto_market.abandoned_50 == False
    assert auto_market.is_going_to_flip == False

    token_client.price = 0.51
    auto_market.job()
    assert auto_market.abandoned_50 == False
    assert auto_market.is_going_to_flip == False

    token_client.price = 0.64
    auto_market.job()
    assert auto_market.abandoned_50 == True
    assert auto_market.is_going_to_flip == False

    token_client.price = 0.53
    auto_market.job()
    assert auto_market.abandoned_50 == True
    assert auto_market.is_going_to_flip == True

    assert auto_market.shares[market.tokens[0].token_id] == 0
    assert auto_market.shares[market.tokens[1].token_id] == 0

    token_client.price = 0.15
    auto_market.job()
    assert auto_market.abandoned_50 == True
    assert auto_market.is_going_to_flip == True

    assert auto_market.shares[market.tokens[0].token_id] > 0
    assert auto_market.shares[market.tokens[1].token_id] == 0
