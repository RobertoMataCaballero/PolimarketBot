from source.polymarket.models.token import Token


class Market:
    def __init__(self,
                 market_id: str,
                 event_id: str,
                 slug: str,
                 name: str,
                 condition_id: str,
                 closed: str,
                 tokens: [Token] = ()):
        self.market_id = market_id
        self.event_id = event_id
        self.slug = slug
        self.name = name
        self.condition_id = condition_id
        self.closed = closed.lower() == "true"
        self.tokens = tokens

    def __eq__(self, other):
        return self.condition_id == other.condition_id

    def __str__(self):
        return f"Market {self.name} - {self.closed} - {self.condition_id}"
