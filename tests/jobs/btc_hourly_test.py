from source.interactor.btc.btc_hourly_automarket import BTCHourlyMarket
from tests.mocks.market import MarketMocks
from tests.mocks.order_client_mock import OrderClientMock
from tests.mocks.token_client_mock import TokenClientInverseMock


def test_abandoned_50():
    return
    market = MarketMocks.market()
    token = market.tokens[0]
    token_client = TokenClientInverseMock(token_id=token.token_id)
    auto_market = BTCHourlyMarket(
        market=market,
        token_client=token_client,
        order_client=OrderClientMock()
    )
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

    token_client.price = 0.61
    auto_market.job()
    assert auto_market.abandoned_50 == True
    assert auto_market.is_going_to_flip == False

    token_client.price = 0.53
    auto_market.job()
    assert auto_market.abandoned_50 == True
    assert auto_market.is_going_to_flip == True
