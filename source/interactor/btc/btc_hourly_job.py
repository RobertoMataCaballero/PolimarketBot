import schedule

from source.interactor.btc.btc_hourly import get_current_event_id, buy_job, print_prices
from source.logger.logger import logger


def start_jobs():
    logger.debug("Starting jobs")
    manual_jobs()
    schedule_jobs()
    logger.debug("Jobs started")


def manual_jobs():
    get_current_event_id()
    buy_job()
    print_prices()


def schedule_jobs():
    schedule.every(1).hour.at(":01").do(get_current_event_id)
    schedule.every(1).hour.at(":59").do(print_prices)
    schedule.every(1).minute.do(buy_job)
