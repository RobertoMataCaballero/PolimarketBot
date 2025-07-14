import requests

from source.config.debug import is_debug_active
from source.logger.logger import logger
from source.polymarket.events import get_event
from source.polymarket.models.event import Event
from source.polymarket.models.serie import Serie

slug_russia_ukraine_ceasefire = "russia-x-ukraine-ceasefire"
slug_btc_updown_hourly = "btc-up-or-down-hourly"
slug_btc_updown_daily = "btc-up-or-down-daily"


def get_serie_json(slug: str):
    url = "https://gamma-api.polymarket.com/series"
    querystring = {"slug": slug}

    response = requests.request("GET", url, params=querystring, verify=is_debug_active != True)
    json = response.json()
    return json


def get_serie_events(slug: str):
    serie = get_serie_json(slug)
    events = serie[0]["events"]
    return events


def get_serie_event(slug: str, title: str) -> Event | None:
    events_full = get_serie_events(slug)

    events = []
    for event in events_full:
        is_event_closed = event.get("closed") is True
        is_event_archived = event.get("archived") is True
        if is_event_closed or is_event_archived:
            continue
        else:
            events.append(event)

    for event in events:
        event_id: str | None = event.get("id")
        event_title: str | None = event.get("title")
        if title in event_title:
            domain = get_event(event_id=event_id)
            return domain
    return None


def get_serie(slug: str) -> Serie | None:
    series = get_serie_json(slug)
    if not series:
        return None
    serie = series[0]

    events_json = serie["events"]

    events: list[Event] = []
    for event_json in events_json:
        closed = event_json.get("closed")
        if closed:
            continue
        event = get_event(event_id=event_json.get("id"))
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
    serie = get_serie(slug_russia_ukraine_ceasefire)
    # serie = get_serie_events(slug_russia_ukraine_ceasefire)
    logger.debug(f"Serie: {serie}")


debug()
