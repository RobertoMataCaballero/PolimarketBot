from source.interactor.historic_event import get_historic_event
from source.polymarket.series import get_serie_events, slug_btc_updown_daily, slug_russia_ukraine_ceasefire


def get_historic_serie(slug: str):
    events = get_serie_events(slug)
    array = []
    counter = 0
    for event in events:
        event_id = event["id"]
        event_name = event["title"]
        is_event_closed = event["closed"]
        #if counter > 5:
        #    break
        if not is_event_closed:
            continue
        event_historic = get_historic_event(event_id)
        array.append(event_historic)
        counter += 1

    return array

def debug():
    slug = slug_btc_updown_daily
    result = get_historic_serie(slug)
    print(result)

debug()