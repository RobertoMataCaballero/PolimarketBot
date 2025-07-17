from source.interactor.models.auto_market import AutoMarket
from tests.mocks.market import MarketMocks
from tests.mocks.order_client_mock import OrderClientMock
from tests.mocks.token_client_mock import TokenClientFixedMock


class AutoMarketMocks:
    @staticmethod
    def auto_market():
        auto_market = AutoMarket(
            market=MarketMocks.market(),
            token_client=TokenClientFixedMock(),
            order_client=OrderClientMock()
        )
        return auto_market
