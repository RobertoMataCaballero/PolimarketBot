import requests

from source.config.debug import is_debug_active
from source.logger.logger import logger
from source.polymarket.constants import TIMEOUT
from source.polymarket.events import EventClientProtocol, EventClient
from source.polymarket.models.event import Event
from source.polymarket.models.serie import Serie
from source.polymarket.type_alias import EventId

slug_russia_ukraine_ceasefire = "russia-x-ukraine-ceasefire"
slug_btc_updown_hourly = "btc-up-or-down-hourly"
slug_btc_updown_daily = "btc-up-or-down-daily"

from typing import Protocol, runtime_checkable


@runtime_checkable
class SerieClientProtocol(Protocol):
    def get_serie_event(self, slug: str, title: str) -> Event | None:
        ...

    def get_serie(self, slug: str) -> Serie | None:
        ...


class SerieClient(SerieClientProtocol):
    def __init__(self,
                 event_client: EventClientProtocol = EventClient()):
        self.event_client = event_client

    @staticmethod
    def get_serie_json(slug: str):
        url = "https://gamma-api.polymarket.com/series"
        querystring = {"slug": slug}

        response = requests.request(method="GET",
                                    url=url,
                                    params=querystring,
                                    verify=not is_debug_active,
                                    timeout=TIMEOUT)
        json = response.json()
        if json and len(json) > 0:
            return json[0]
        return None

    @staticmethod
    def get_serie_events(slug: str):
        serie = SerieClient.get_serie_json(slug=slug)
        events = serie["events"]
        return events

    def get_serie_event(self, slug: str, title: str) -> Event | None:
        events_full = self.get_serie_events(slug=slug)

        events = []
        for event in events_full:
            is_event_closed = event.get("closed") is True
            is_event_archived = event.get("archived") is True
            if is_event_closed or is_event_archived:
                continue
            else:
                events.append(event)

        for event in events:
            event_id: EventId | None = event.get("id")
            event_title: str | None = event.get("title")
            if event_id and event_title and title in event_title:
                domain = self.event_client.get_event(event_id=event_id)
                return domain
        return None

    def get_serie(self, slug: str) -> Serie | None:
        serie = self.get_serie_json(slug)

        events_json = serie["events"]

        events: list[Event] = []
        for event_json in events_json:
            is_event_closed = event_json.get("closed") is True
            is_event_archived = event_json.get("archived") is True
            if is_event_closed or is_event_archived:
                continue
            event_id: EventId | None = event_json.get("id")
            if not event_id:
                continue
            event = self.event_client.get_event(event_id=event_id)
            if event:
                events.append(event)

        serie = Serie(
            serie_id=serie.get("id"),
            name=serie.get("title"),
            slug=slug,
            closed=serie.get("closed"),
            events=events
        )

        return serie


def debug():
    serie_client = SerieClient()
    serie = serie_client.get_serie(slug=slug_russia_ukraine_ceasefire)
    # serie = get_serie_events(slug_russia_ukraine_ceasefire)
    logger.debug(f"Serie: {serie}")
