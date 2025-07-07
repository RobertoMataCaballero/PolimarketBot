from source.logger.logger import logger
from source.polymarket.client import client
from source.polymarket.models.market import Market
from source.polymarket.models.token import Token


def get_market(condition_id: str, market_id: str = "", mini_name: str= "", event_id: str = "") -> Market | None:
    json = client.get_market(condition_id)
    if not json:
        return None

    market_json = client.get_market(condition_id)
    tokens: list[Token] = []
    tokens_json = market_json["tokens"]
    for token_json in tokens_json:
        token = Token(token_id=token_json["token_id"],
                      name=token_json["outcome"],
                      price=token_json["price"],
                      winner=token_json["winner"])
        tokens.append(token)


    market = Market(market_id=market_id,
                    event_id=event_id,
                    slug=market_json["market_slug"],
                    name=market_json["question"],
                    mini_name=mini_name,
                    condition_id=condition_id,
                    closed=market_json["closed"],
                    tokens=tokens)
    return market


def debug():
    condition_id = "0xd0a8106215978d35e10e9bf251f9690f8e3f22e1e9f3b51e95c2fbe578bc1d6b"
    market_id = 558469
    event_id = 30441

    market = get_market(condition_id, market_id, event_id)
    logger.debug(market)


# debug()
