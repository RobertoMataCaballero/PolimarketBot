import requests

from source.config.debug import is_debug_active
from source.logger.logger import logger
from source.polymarket.constants import TIMEOUT
from source.polymarket.markets import MarketClient, MarketClientProtocol
from source.polymarket.models.event import Event
from source.polymarket.models.market import Market
from source.polymarket.type_alias import EventId

id_bitcoin_up_or_down_july_26_6pm_et = "33985"
id_bitcoin_up_or_down_on_june_13 = "26692"
id_bitcoin_price_on_july_9 = "30441"

from typing import Protocol, runtime_checkable


@runtime_checkable
class EventClientProtocol(Protocol):
    def get_event(self, event_id: EventId) -> Event | None:
        ...


class EventClient(EventClientProtocol):
    def __init__(self,
                 market_client: MarketClientProtocol = MarketClient()):
        self.market_client = market_client

    @staticmethod
    def get_event_json(event_id: EventId):
        url = "https://gamma-api.polymarket.com/events"
        querystring = {"id": event_id}

        response = requests.request("GET",
                                    url,
                                    params=querystring,
                                    verify=not is_debug_active,
                                    timeout=TIMEOUT)
        json = response.json()
        if json and len(json) > 0:
            return json[0]
        return None

    def get_event(self, event_id: EventId) -> Event | None:
        json = self.get_event_json(event_id)
        if not json:
            return None

        markets_json = json["markets"]
        series_json = json.get("series")
        serie_id = ""
        if series_json and len(series_json) > 0:
            serie_id = series_json[0].get("id")

        markets: list[Market] = []
        for market_json_event in markets_json:
            condition_id = market_json_event["conditionId"]
            market_id = market_json_event["id"]
            mini_name = market_json_event.get("groupItemTitle")
            market = self.market_client.get_market(
                condition_id=condition_id,
                market_id=market_id,
                event_id=event_id,
                mini_name=mini_name
            )
            if market:
                markets.append(market)

        markets.sort(key=lambda market: market.market_id)

        event = Event(event_id=f"{event_id}",
                      serie_id=serie_id,
                      name=json["title"],
                      slug=json["slug"],
                      closed=json["closed"],
                      markets=markets)

        return event


def debug():
    event_client = EventClient()
    event = event_client.get_event(event_id=id_bitcoin_price_on_july_9)
    logger.debug(f"Event: {event}")
