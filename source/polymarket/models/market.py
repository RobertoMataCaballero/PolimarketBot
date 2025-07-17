from source.polymarket.models.token import Token
from source.polymarket.type_alias import MarketId, EventId, ConditionId


class Market:
    def __init__(self,
                 market_id: MarketId,
                 event_id: EventId,
                 slug: str,
                 name: str,
                 mini_name: str,
                 condition_id: ConditionId,
                 closed: str,
                 tokens: list[Token] = []):
        self.market_id = market_id
        self.event_id = event_id
        self.slug = slug
        self.name = name
        if mini_name is None:
            self.mini_name = ""
        else:
            self.mini_name = mini_name
        self.condition_id = condition_id
        if isinstance(closed, bool):
            self.closed: bool = closed
        else:
            self.closed: bool = closed.lower() == "true"
        self.tokens = tokens

    def __eq__(self, other):
        return self.condition_id == other.condition_id

    def __str__(self):
        id_to_print = "" if self.market_id == "" else f"({self.market_id}) "
        name_to_print = self.name if self.mini_name == "" else self.mini_name
        return f"{name_to_print} {id_to_print}- {self.closed} - {self.condition_id}"

    def get_token_with_name(self, name: str) -> Token | None:
        for token in self.tokens:
            if token.name.lower() == name.lower():
                return token
        return None
