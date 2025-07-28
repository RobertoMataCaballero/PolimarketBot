import requests

from source.config.debug import is_debug_active
from source.logger.logger import logger
from source.polymarket.constants import TIMEOUT


def get_historic_prices(token_id: str,
                        start: int,
                        end: int,
                        interval: str | None = None):
    url = "https://clob.polymarket.com/prices-history"

    start = str(int(start))  # convert to string for the query
    end = str(int(end))  # convert to string for the query
    querystring = {"startTs": start,
                   "endTs": end,
                   "market": token_id}
    if interval is not None:
        querystring["interval"] = interval

    response = requests.request("GET",
                                url,
                                params=querystring,
                                verify=not is_debug_active,
                                timeout=TIMEOUT)
    json = response.json()
    history = json["history"]

    return history


def debug():
    token_id = "51535982542967505498689002177727296606573523102415738335004975800591736848483"
    start = "1750010400"  # unix timestamp
    end = "1750014000"  # unix timestamp
    historic = get_historic_prices(token_id, start, end)
    logger.debug(historic)
