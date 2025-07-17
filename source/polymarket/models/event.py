from source.polymarket.models.market import Market
from source.polymarket.type_alias import EventId, SerieId


class Event:
    def __init__(self,
                 event_id: EventId,
                 serie_id: SerieId,
                 name: str,
                 slug: str,
                 closed: str,
                 markets: list[Market] = []):
        self.event_id = event_id
        self.serie_id = serie_id
        self.name = name
        self.slug = slug
        if isinstance(closed, bool):
            self.closed: bool = closed
        else:
            self.closed: bool = closed.lower() == "true"
        self.markets = markets

    def __eq__(self, other):
        return self.event_id == other.event_id

    def __str__(self):
        return f"{self.name} ({self.event_id})"
