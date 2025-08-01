import schedule

from source.dates.esp_timezone import get_local_et_12pm_hour_string
from source.dates.et_timezone import ETDateUtils
from source.interactor.models.auto_event import AutoEvent
from source.interactor.models.auto_job import AutoJob
from source.logger.logger import logger
from source.polymarket.constants import YES
from source.polymarket.series import SerieClient, SerieClientProtocol

class BTCDailyPriceJob(AutoJob):
    def __init__(self,
                 serie_client: SerieClientProtocol = SerieClient()):
        super().__init__()
        self.serie_client = serie_client
        self.event: AutoEvent | None = None
        self.serie_slug = "btc-daily-neg-risk"
        self.dollars_to_invest = 2.0

    def manual(self):
        self.get_current_event()
        if not self.event:
            logger.error("Event not found")
            return

    def get_current_event(self):
        expected_title = ETDateUtils.get_et_day_month_for_dailies()
        event = self.serie_client.get_serie_event(self.serie_slug, expected_title)
        if event:
            self.event = AutoEvent(event)
        else:
            logger.error(f"Event with title '{expected_title}' not found in serie '{self.serie_slug}'")
            self.event = None

    def schedule(self):
        hour = get_local_et_12pm_hour_string()
        time_init = f"{hour}:04"

        schedule.every(1).day.at(time_init).do(self.get_current_event)
        schedule.every(1).day.at(time_init).do(self.buy)

    def buy(self):
        if not self.event:
            logger.error("Event not found")
            return
        if not self.event.markets or len(self.event.markets) == 0:
            logger.error("Markets not found")
            return
        first_market = self.event.markets[0]
        last_market = self.event.markets[-1]
        token = last_market.market.get_token_with_name(YES)
        price = last_market.get_price(token.token_id)
        last_market.buy_token(token, self.dollars_to_invest, price)

def debug():
    logger.debug("debug")
    job = BTCDailyPriceJob()
    logger.debug(job)
