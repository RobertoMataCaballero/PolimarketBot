import json

from source.dates.et_timezone import ETDateUtils
from source.dates.iso_dates import get_datetime_from_iso
from source.interactor.analysis.event_times import get_event_times_daily, get_event_times_hourly, \
    get_event_times_from_string
from source.logger.logger import logger
from source.polymarket.events import EventClient
from source.polymarket.historic_price import get_historic_prices
from source.polymarket.type_alias import EventId


def get_historic_event(event_id: EventId,
                       event_client: EventClient = EventClient()) -> dict:
    event = event_client.get_event_json(event_id)
    title = event["title"]
    date_str = event["endDate"]
    date = get_datetime_from_iso(date_str)
    date_et = ETDateUtils.get_et_datetime(date)
    times = get_event_times_from_string(title)
    start_timestamp = times.start.timestamp()
    end_timestamp = times.end.timestamp()
    clob_str = event["markets"][0]["clobTokenIds"]
    token = json.loads(clob_str)[0]
    json_historic = get_historic_prices(token_id=token,
                                        start=start_timestamp,
                                        end=end_timestamp)
    return json_historic


def debug():
    event_id = "21294"
    historic = get_historic_event(event_id)
    logger.debug(f"Historic: {historic}")
