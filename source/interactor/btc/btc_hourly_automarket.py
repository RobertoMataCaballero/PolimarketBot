from source.dates.et_timezone import ETDateUtils
from source.interactor.models.auto_market import AutoMarket
from source.polymarket.clients.OrderClient import OrderClient, OrderClientProtocol
from source.polymarket.clients.TokenClient import TokenClient, TokenClientProtocol
from source.polymarket.models.market import Market
from source.polymarket.models.token import Token


class BTCHourlyMarket(AutoMarket):
    def __init__(
            self,
            market: Market,
            token_client: TokenClientProtocol = TokenClient(),
            order_client: OrderClientProtocol = OrderClient(),
            et_date_utils: ETDateUtils = ETDateUtils()
    ):
        super().__init__(
            market=market,
            token_client=token_client,
            order_client=order_client,
            et_date_utils=et_date_utils
        )
        self.abandoned_50 = False
        self.is_going_to_flip = False

    def should_buy(self, token: Token) -> bool:
        already_bought = any(share != 0 for share in self.shares.values())
        minute = self.et_date_utils.get_et_datetime_now().minute
        favourite_token = self.favourite_token()
        price = favourite_token.price
        """ The `price` attribute is expected to be a float value between 0 and 1 (e.g., 0.33)."""

        if already_bought:
            return False
        if minute < 3 or minute > 58:
            return False
        if self.is_going_to_flip and token == self.favourite_token() and token.price <= 0.84:
            return True # return True for linear safe prediction
        if self.abandoned_50 and (0.50 < price < 0.55):
            self.is_going_to_flip = True
        if price > 0.63:
            self.abandoned_50 = True
            if 3 < minute <= 10 and token == self.favourite_token():
                return False # return True for linear prediction
        return False
