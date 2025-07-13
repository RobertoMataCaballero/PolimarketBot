from source.interactor.models.auto_event import AutoEvent
from source.logger.logger import logger
from source.polymarket.models.serie import Serie
from source.polymarket.series import get_serie


class AutoSerie:
    def __init__(self,
                 serie: Serie):
        self.serie = serie
        self.events = [AutoEvent(event) for event in serie.events if not event.closed]

    def __eq__(self, other):
        return self.serie == other.serie

    def __str__(self):
        return f"{self.serie}"

    def update_prices(self):
        for auto_event in self.events:
            if not auto_event.event.closed:
                auto_event.update_prices()
        all_closed = all([auto_event.event.closed for auto_event in self.events])
        if all_closed:
            self.serie.closed = True
            logger.info(f"Serie {self.serie} closed")

    def update(self):
        serie = get_serie(self.serie.slug)
        if not serie:
            return
        self.serie = serie
        new_children = [
            AutoEvent(event) for event in serie.events if
            not event.closed and event.event_id not in {ae.event.event_id for ae in self.events}
        ]
        self.events.extend(new_children)
