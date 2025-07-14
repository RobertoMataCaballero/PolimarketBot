import calendar

import schedule

from source.dates.et_timezone import get_et_datetime_now
from source.interactor.btc.btc_hourly import get_current_event_id, buy_job, print_prices
from source.interactor.btc.btc_hourly_automarket import BTCHourlyMarket
from source.interactor.models.auto_job import AutoJob
from source.interactor.models.auto_market import AutoMarket
from source.logger.logger import logger
from source.polymarket.series import slug_btc_updown_hourly, get_serie_event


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

job = None
class BTCHourlyJob(AutoJob):
    def __init__(self):
        super().__init__()
        self.market: AutoMarket | None = None
        self.serie_slug = slug_btc_updown_hourly
        self.dollars_to_invest = 2.0

    def manual(self):
        self.get_current_market()
        if not self.market:
            logger.error("Market not found")
            return

    def get_current_market(self):
        datetime = get_et_datetime_now()
        hour = datetime.hour
        hour_am_pm = f"{hour % 12 or 12}{datetime.strftime('%p')}"  # e.g., '11PM'
        day = datetime.day
        month = calendar.month_name[datetime.month]
        expected_title = f"{month} {day}, {hour_am_pm}"
        event = get_serie_event(self.serie_slug, expected_title)
        if event and event.markets and len(event.markets) > 0:
            market = event.markets[0]
            self.market = BTCHourlyMarket(market)
        else:
            logger.error("Market not found")
            self.market = None
            return

    def buy(self):
        if not self.market:
            logger.error("Market not found")
            return
        self.market.job()


    def schedule(self):
        if not self.market:
            logger.error("Market not found")
            return
        schedule.every(1).hour.at(":01").do(self.get_current_market)
        schedule.every(1).minute.do(self.buy)

def start():
    global job
    job = BTCHourlyJob()
    job.start()

start()
