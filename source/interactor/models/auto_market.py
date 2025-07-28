import time
from typing import final
import concurrent.futures

from py_clob_client.clob_types import OrderType, OrderArgs
from py_clob_client.order_builder.constants import BUY, SELL

from source.config.debug import is_test
from source.dates.et_timezone import ETDateUtils
from source.logger.logger import logger
from source.polymarket.clients.OrderClient import OrderClientProtocol, OrderClient
from source.polymarket.clients.TokenClient import TokenClientProtocol, TokenClient
from source.polymarket.constants import WINNER_PRICE
from source.polymarket.models.market import Market
from source.polymarket.models.token import Token
from source.polymarket.type_alias import TokenId, TokenPrice


class AutoMarket:
    def __init__(
            self,
            market: Market,
            token_client: TokenClientProtocol = TokenClient(),
            order_client: OrderClientProtocol = OrderClient(),
            et_date_utils: ETDateUtils = ETDateUtils()
    ):
        self.market = market
        self.autosell_price: TokenPrice = 0.95
        self.shares: dict[str, int] = {}
        for token in market.tokens:
            self.shares[token.token_id] = 0
        self.token_client = token_client
        self.order_client = order_client
        self.et_date_utils = et_date_utils

    def __eq__(self, other):
        return self.market == other.market

    def __str__(self):
        return f"{self.market}"

    @final
    def update_prices(self):
        if self.market.closed:
            return
        for token in self.market.tokens:
            token.price = self.get_price(token_id=token.token_id)
            if token.price == WINNER_PRICE:
                token.winner = True
                self.market.closed = True
                logger.info(f"Market {self.market} closed")

    @final
    def get_price(self, token_id: TokenId, side: str = SELL) -> TokenPrice:
        price: TokenPrice = self.token_client.get_price(token_id=token_id, side=side)
        return price

    @final
    def print_prices(self):
        for token in self.market.tokens:
            logger.info(f"{token}")
        for share in self.shares:
            logger.info(f"{share}: {self.shares[share]}")

    @final
    def favourite_token(self) -> Token:
        favourite_token = None
        for token in self.market.tokens:
            if favourite_token is None or token.price > favourite_token.price:
                favourite_token = token
        return favourite_token

    @final
    def least_favourite_token(self) -> Token:
        least_favourite_token = None
        for token in self.market.tokens:
            if least_favourite_token is None or token.price < least_favourite_token.price:
                least_favourite_token = token
        return least_favourite_token

    @final
    def buy_token(
            self,
            token: Token,
            amount: float,  # Dollars to buy
            price: TokenPrice | None = None,
            order_type: OrderType = OrderType.FAK  # Fill and Kill (FAK) Order
    ) -> bool:
        if price is None:
            price = token.price
        side = BUY
        size = self.dollars_to_shares(amount, token)
        return self.trade_token(token, side, size, price, order_type)

    @final
    def trade_token(
            self,
            token: Token,
            side: str,  # BUY or SELL
            size: int,  # Shares to buy or sell
            price: TokenPrice | None = None,
            order_type: OrderType = OrderType.FAK  # Fill and Kill (FAK) Order
    ) -> bool:
        if price is None:
            price = token.price
        order_args = OrderArgs(
            price=price,
            size=size,
            side=side,
            token_id=token.token_id
        )
        signed_order = self.order_client.create_order(order_args)

        try:
            resp = self.order_client.post_order(order=signed_order, order_type=order_type)
            logger.debug(f"{side} {size} at {price} at ET {self.et_date_utils.get_et_datetime_now()}, token {token}")
            logger.debug(resp)
            if side == SELL:
                if order_type == OrderType.FAK or order_type == OrderType.FOK:
                    self.shares[token.token_id] -= size
            else:
                self.shares[token.token_id] += size
                # Launch auto-sell in separate thread
                with concurrent.futures.ThreadPoolExecutor() as executor:
                    executor.submit(self._place_auto_sell_order, token, size)
        except Exception as e:
            logger.error(f"Tried {order_type} {side} {size} at {price} at ET {self.et_date_utils.get_et_datetime_now()}, token {token}")
            logger.error(f"Error posting order: {e}")
            # Workaround for the case where the order is posted but an error is returned
            # Possible bug at py-clob-client
            if side == BUY:
                self.shares[token.token_id] += size
                # Launch auto-sell in separate thread
                with concurrent.futures.ThreadPoolExecutor() as executor:
                    executor.submit(self._place_auto_sell_order, token, size)
            return False
        return True

    @final
    def _place_auto_sell_order(self, token: Token, size: int):
        if not is_test():
            time.sleep(10)  # Wait a moment before placing sell order
        self.trade_token(
            token=token,
            side=SELL,
            size=size,
            price=self.autosell_price,
            order_type=OrderType.GTC
        )

    @final
    def job(self):
        self.update_prices()
        if self.market.closed:
            return

        self.autosell()
        self.autobuy()

    @final
    def autosell(self):
        for token in self.market.tokens:
            sell = self.should_sell(token)
            if sell:
                shares = self.shares[token.token_id]
                self.trade_token(token, SELL, shares, token.price)

    def should_sell(self, token: Token) -> bool:
        """Determine if the token should be sold."""
        shares = self.shares[token.token_id]
        if shares == 0:
            return False
        if token.winner:
            return True
        if self.market.closed:
            return True
        return False

    @final
    def autobuy(self):
        for token in self.market.tokens:
            buy = self.should_buy(token)
            if buy:
                shares = self.shares_to_buy(token)
                self.trade_token(token, BUY, shares, token.price)

    def should_buy(self, token: Token) -> bool:
        """Determine if the token should be bought."""
        if token.winner:
            return False
        if self.market.closed:
            return False
        return False

    def shares_to_buy(self, token: Token) -> int:
        # Minimum shares to buy is 5 and one dollar worth of shares
        price = round(token.price, 2)
        if price <= 0:
            return 0
        shares = 1.0 / price
        if shares < 5:
            shares = 5
        else:
            shares = round(shares, 0) + 1
        return shares

    @final
    @staticmethod
    def dollars_to_shares(dollars: float, token: Token) -> int:
        return int(round(dollars / token.price, 0) + 1)
