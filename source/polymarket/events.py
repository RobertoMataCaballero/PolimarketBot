import requests

from source.config.debug import is_debug_active
from source.logger.logger import logger

id_bitcoin_up_or_down_on_june_13 = 26692


def get_event(event_id: int):
    url = "https://gamma-api.polymarket.com/events"
    querystring = {"id": event_id}

    response = requests.request("GET", url, params=querystring, verify=is_debug_active != True)
    json = response.json()
    return json[0] if json else None


def debug():
    event = get_event(id_bitcoin_up_or_down_on_june_13)
    logger.debug(f"Event: {event}")
