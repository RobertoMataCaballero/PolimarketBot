import schedule

from source.dates.esp_timezone import get_esp_datetime
from source.dates.et_timezone import get_et_datetime_now
from source.interactor.btc.btc_daily import get_current_event_id, buy_job, print_prices
from source.logger.logger import logger


def start_jobs():
    logger.debug("Starting jobs")
    manual_jobs()
    schedule_jobs()
    logger.debug("Jobs started")

def manual_jobs():
    get_current_event_id()

def schedule_jobs():
    specific_et_time = get_et_datetime_now().replace(hour=12, minute=0, second=0, microsecond=0)
    specific_et_time = get_esp_datetime(specific_et_time)
    hour_init = specific_et_time.strftime("%H")
    logger.debug("Specific time (12 PM ET): %s", hour_init)

    schedule.every(1).day.at(f"{hour_init}:01").do(get_current_event_id)
    schedule.every(1).day.at("07:30").do(buy_job)
