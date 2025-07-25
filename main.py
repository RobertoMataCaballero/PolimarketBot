# Press Double Shift to search everywhere for classes, files, tool windows, actions, and settings.
import time

import schedule

from source.dates.esp_timezone import debug
from source.interactor.accounts import polygambler_job
from source.interactor.btc import btc_hourly_job, btc_daily_job, btc_daily_price
from source.interactor.main import get_status
from source.logger.logger import logger


def startup():
    logger.info("Starting up...")
    time.sleep(1)
    get_status()
    time.sleep(1)
    debug()
    launch_jobs()
    time.sleep(1)
    loop()

def launch_jobs():
    time.sleep(1) # Pauses execution for 1 second
    btc_hourly_job.start()
    time.sleep(1)
    btc_daily_job.start()
    time.sleep(1)
    btc_daily_price.start()
    time.sleep(1)
    polygambler_job.start()

def loop():
    logger.info("Scheduler started. Press Ctrl+C to exit.")
    # Keep the script running to allow the scheduler to operate
    while True:
        schedule.run_pending()
        time.sleep(5)


if __name__ == '__main__':
    startup()

# See PyCharm help at https://www.jetbrains.com/help/pycharm/
