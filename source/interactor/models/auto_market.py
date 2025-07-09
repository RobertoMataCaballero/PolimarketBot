from py_clob_client.clob_types import OrderType, OrderArgs

from source.dates.et_timezone import get_et_datetime_now
from source.logger.logger import logger
from source.polymarket.client import client
from source.polymarket.constants import WINNER_PRICE
from source.polymarket.models.market import Market
from py_clob_client.order_builder.constants import BUY, SELL

from source.polymarket.models.token import Token


class AutoMarket:
    def __init__(self,
                 market: Market):
        self.market = market

    def __eq__(self, other):
        return self.market == other.market

    def __str__(self):
        return f"{self.market}"

    def update_prices(self):
        if self.market.closed:
            return
        for token in self.market.tokens:
            token.price = self.get_price(token.token_id)
            if token.price == WINNER_PRICE:
                token.winner = True
                self.market.closed = True
                logger.info(f"Market {self.market} closed")

    @staticmethod
    def get_price(token_id: str, side: str = SELL) -> float:
        price: float = float(client.get_price(token_id, side=side).get("price"))
        return round(price, 3)

    def print_prices(self):
        for token in self.market.tokens:
            print(f"{token}")

    @staticmethod
    def buy_token(
            token: Token,
            amount: float, # Dollars to buy
            price: float = None,
            order_type: OrderType = OrderType.FAK # Fill and Kill (FAK) Order
    ) -> bool:
        if price is None:
            price = token.price
        side = BUY
        size = int(round(amount / price, 0) + 1)
        return AutoMarket.trade_token(token, side, size, price, order_type)

    @staticmethod
    def trade_token(
            token: Token,
            side: str, # BUY or SELL
            size: int, # Shares to buy or sell
            price: float = None,
            order_type: OrderType = OrderType.FAK # Fill and Kill (FAK) Order
    ) -> bool:
        if price is None:
            price = token.price
        order_args = OrderArgs(
            price=price,
            size=size,
            side=side,
            token_id=token.token_id
        )
        signed_order = client.create_order(order_args)

        try:
            resp = client.post_order(order=signed_order, orderType=order_type)
            logger.debug(f"{side} {size} at {price} at ET {get_et_datetime_now()}, token {token}")
            logger.debug(resp)
        except Exception as e:
            logger.error(f"Tried {side} {size} at {price} at ET {get_et_datetime_now()}, token {token}")
            logger.error(f"Error posting order: {e}")
            return False
        return True
