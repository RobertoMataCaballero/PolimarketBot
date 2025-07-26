from source.interactor.analysis.historic_event import get_historic_event
from source.logger.logger import logger
from source.polymarket.series import SerieClient


def get_historic_serie(slug: str,
                       series_client: SerieClient = SerieClient()):
    events = series_client.get_serie_events(slug)
    array = []
    counter = 0
    for event in events:
        event_id = event["id"]
        event_name = event["title"]
        is_event_closed = event.get("closed") is True
        is_event_archived = event.get("archived") is True
        # if counter > 5:
        #    break
        if not is_event_closed:
            continue
        event_historic = get_historic_event(event_id)
        array.append(event_historic)
        counter += 1

    return array


def debug():
    slug = "asdfgdgssd"
    result = get_historic_serie(slug)
    logger.debug(f"Result: {result}")
