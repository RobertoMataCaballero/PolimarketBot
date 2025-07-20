from typing import Protocol, runtime_checkable

from py_clob_client.client import ClobClient

from source.logger.logger import logger
from source.polymarket.client import client as poly_client
from source.polymarket.type_alias import TokenId, TokenPrice


@runtime_checkable
class TokenClientProtocol(Protocol):
    def get_price(self, token_id: TokenId, side: str) -> TokenPrice | None:
        ...


class TokenClient(TokenClientProtocol):
    def __init__(self, client: ClobClient = poly_client):
        self.client = client

    def get_price(self,
                  token_id: TokenId,
                  side: str) -> TokenPrice | None:
        json = self.client.get_price(token_id=token_id, side=side)
        if not json:
            return None
        price = json.get("price")
        if price is None:
            return None
        if not isinstance(price, float):
            try:
                price = float(price)
            except ValueError as e:
                logger.error(f"Failed to convert price to float: {e}")
                return None
        return round(price, 3)
