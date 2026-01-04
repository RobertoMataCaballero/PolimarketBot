# Press Double Shift to search everywhere for classes, files, tool windows, actions, and settings.
import time

import schedule

from source.config.debug import is_test
from source.dates.esp_timezone import debug
from source.interactor.accounts.polygambler_job import PolyGamblerJob
from source.interactor.btc.btc_daily_job import BTCDailyJob
from source.interactor.btc.btc_hourly_job import BTCHourlyJob
from source.interactor.btc.btc_daily_price import BTCDailyPriceJob
from source.interactor.main import get_status
from source.interactor.models.auto_job import AutoJob
from source.logger.logger import logger

jobs: list[AutoJob] = []


def startup():
    logger.info("Starting up...")
    if is_test():
        logger.critical("Running in test mode, skipping script launch.")
        return
    time.sleep(1)
    get_status()
    time.sleep(1)
    debug()
    launch_jobs()
    time.sleep(1)
    loop()


def launch_jobs():
    global jobs
    # Usar AMBOS: Daily y Hourly para máximas oportunidades
    jobs = [
        # BTCDailyJob(),    # Mercados diarios
        BTCHourlyJob()    # Mercados cada hora
    ]
    for job in jobs:
        job.start()
        time.sleep(1)  # Pauses execution for 1 second


def loop():
    logger.info("Scheduler started. Press Ctrl+C to exit.")
    # Keep the script running to allow the scheduler to operate
    while True:
        schedule.run_pending()
        time.sleep(5)


if __name__ == '__main__':
    startup()

# See PyCharm help at https://www.jetbrains.com/help/pycharm/
