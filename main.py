# Press Double Shift to search everywhere for classes, files, tool windows, actions, and settings.
import time

import schedule

from source.dates.esp_timezone import debug
from source.interactor.btc import btc_hourly_job, btc_daily_job, btc_daily_price
from source.interactor.main import get_status
from source.logger.logger import logger


def startup():
    logger.info("Starting up...")
    get_status()
    debug()
    launch_jobs()
    loop()

def launch_jobs():
    btc_hourly_job.start_jobs()
    btc_hourly_job.start()
    btc_daily_job.start()
    btc_daily_price.start()

def loop():
    logger.info("Scheduler started. Press Ctrl+C to exit.")
    # Keep the script running to allow the scheduler to operate
    while True:
        schedule.run_pending()
        time.sleep(5)


if __name__ == '__main__':
    startup()

# See PyCharm help at https://www.jetbrains.com/help/pycharm/
