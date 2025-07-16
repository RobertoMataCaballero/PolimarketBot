from source.polymarket.models.event import Event
from source.polymarket.type_alias import SerieId


class Serie:
    def __init__(self,
                 serie_id: SerieId,
                 name: str,
                 slug: str,
                 closed: str,
                 events: list[Event] = ()):
        self.serie_id = serie_id
        self.name = name
        self.slug = slug
        if isinstance(closed, bool):
            self.closed: bool = closed
        else:
            self.closed: bool = closed.lower() == "true"
        self.events = events

    def __eq__(self, other):
        return self.serie_id == other.serie_id

    def __str__(self):
        return f"{self.name} ({self.serie_id})"
