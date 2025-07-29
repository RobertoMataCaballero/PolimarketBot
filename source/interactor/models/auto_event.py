from source.interactor.models.auto_market import AutoMarket
from source.logger.logger import logger
from source.polymarket.events import EventClientProtocol, EventClient
from source.polymarket.models.event import Event


class AutoEvent:
    def __init__(self,
                 event: Event,
                 event_client: EventClientProtocol = EventClient()):
        self.event = event
        self.markets: list[AutoMarket] = []
        if event:
            self.markets = [AutoMarket(market) for market in event.markets if not market.closed]
        self.event_client = event_client

    def __eq__(self, other):
        return self.event == other.event

    def __str__(self):
        return f"{self.event}"

    def update_prices(self):
        for auto_market in self.markets:
            if not auto_market.market.closed:
                auto_market.update_prices()
        all_closed = all([auto_market.market.closed for auto_market in self.markets])
        if all_closed:
            self.event.closed = True
            logger.info(f"Event {self.event} closed")

    def update(self):
        event = self.event_client.get_event(self.event.event_id)
        if not event:
            return
        self.event = event
        new_children = [
            AutoMarket(market) for market in event.markets if
            not market.closed and market.market_id not in {am.market.market_id for am in self.markets}
        ]
        self.markets.extend(new_children)
