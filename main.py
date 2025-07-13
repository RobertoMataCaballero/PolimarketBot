# Press Double Shift to search everywhere for classes, files, tool windows, actions, and settings.
import time

import schedule

from source.dates.esp_timezone import debug
import source.interactor.btc.btc_hourly_job as btc_hourly_job
import source.interactor.btc.btc_daily_job as btc_daily_job
import source.interactor.btc.btc_daily_price as btc_daily_price
from source.interactor.main import get_status
from source.logger.logger import logger


def startup():
    logger.info("Starting up...")
    get_status()
    debug()
    btc_hourly_job.start_jobs()
    btc_daily_job.start_jobs()
    btc_daily_price.start()
    loop()

def loop():
    logger.info("Scheduler started. Press Ctrl+C to exit.")
    # Keep the script running to allow the scheduler to operate
    while True:
        schedule.run_pending()
        time.sleep(5)

if __name__ == '__main__':
    startup()

# See PyCharm help at https://www.jetbrains.com/help/pycharm/
