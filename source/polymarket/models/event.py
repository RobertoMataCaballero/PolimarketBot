from source.polymarket.models.market import Market


class Event:
    def __init__(self,
                 event_id: str,
                 serie_id: str,
                 title: str,
                 slug: str,
                 closed: str,
                 markets: [Market] = ()):
        self.event_id = event_id
        self.serie_id = serie_id
        self.title = title
        self.slug = slug
        self.closed = closed.lower() == "true"
        self.markets = markets

    def __eq__(self, other):
        return self.event_id == other.event_id

    def __str__(self):
        return f"Event: {self.title} ({self.event_id})"
