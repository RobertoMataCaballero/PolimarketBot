from typing import Protocol, runtime_checkable

from py_clob_client.client import ClobClient

from source.logger.logger import logger
from source.polymarket.client import client as poly_client
from source.polymarket.models.market import Market
from source.polymarket.models.token import Token


@runtime_checkable
class MarketClientProtocol(Protocol):
    def get_market(self,
                   condition_id: str,
                   market_id: str = "",
                   mini_name: str = "",
                   event_id: str = "") -> Market | None:
        ...


class MarketClient(MarketClientProtocol):
    def __init__(self, client: ClobClient = poly_client):
        self.client = client

    def get_market(self,
                   condition_id: str,
                   market_id: str = "",
                   mini_name: str = "",
                   event_id: str = "") -> Market | None:
        json = self.client.get_market(condition_id)
        if not json:
            return None

        tokens: list[Token] = []
        tokens_json = json.get("tokens")
        for token_json in tokens_json:
            token = Token(token_id=token_json.get("token_id"),
                          name=token_json.get("outcome"),
                          price=token_json.get("price"),
                          winner=token_json.get("winner"))
            tokens.append(token)

        market = Market(market_id=market_id,
                        event_id=event_id,
                        slug=json.get("market_slug"),
                        name=json.get("question"),
                        mini_name=mini_name,
                        condition_id=condition_id,
                        closed=json.get("closed"),
                        tokens=tokens)
        return market


def debug():
    market_client = MarketClient()
    condition_id = "0xd0a8106215978d35e10e9bf251f9690f8e3f22e1e9f3b51e95c2fbe578bc1d6b"
    market_id = "558469"
    event_id = "30441"
    mini_name = "105-107k"

    market = market_client.get_market(condition_id=condition_id,
                                      market_id=market_id,
                                      mini_name=mini_name,
                                      event_id=event_id)
    logger.debug(market)
