import requests

from source.config.debug import is_debug_active
from source.logger.logger import logger

slug_russia_ukraine_ceasefire = "russia-x-ukraine-ceasefire"
slug_btc_updown_hourly = "btc-up-or-down-hourly"
slug_btc_updown_daily = "btc-up-or-down-daily"


def get_serie(slug: str):
    url = "https://gamma-api.polymarket.com/series"
    querystring = {"slug": slug}

    response = requests.request("GET", url, params=querystring, verify=is_debug_active != True)
    json = response.json()[0]
    return json


def get_serie_events(slug: str):
    serie = get_serie(slug)
    events = serie["events"]
    return events


def debug():
    # serie = get_serie(slug_russia_ukraine_ceasefire)
    serie = get_serie_events(slug_russia_ukraine_ceasefire)
    logger.debug(f"Serie: {serie}")
