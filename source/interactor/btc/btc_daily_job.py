import schedule

from source.dates.esp_timezone import get_local_et_12pm_hour_string
from source.dates.et_timezone import get_et_day_for_dailies, get_et_monthname_for_dailies
from source.interactor.btc.btc_daily_automarket import BTCDailyMarket
from source.interactor.models.auto_job import AutoJob
from source.interactor.models.auto_market import AutoMarket
from source.logger.logger import logger
from source.polymarket.series import slug_btc_updown_daily, SerieClient, SerieClientProtocol

job = None
class BTCDailyJob(AutoJob):
    def __init__(self,
                 serie_client: SerieClientProtocol = SerieClient()):
        super().__init__()
        self.serie_client = serie_client
        self.market: AutoMarket | None = None
        self.serie_slug = slug_btc_updown_daily

    def manual(self):
        self.get_current_market()
        if not self.market:
            logger.error("Market not found")
            return

    def get_current_market(self):
        day = get_et_day_for_dailies()
        month = get_et_monthname_for_dailies()

        expected_title = f"{month} {day}"
        event = self.serie_client.get_serie_event(self.serie_slug, expected_title)

        if event and event.markets and len(event.markets) > 0:
            market = event.markets[0]
            self.market = BTCDailyMarket(market)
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
        hour_init = get_local_et_12pm_hour_string()
        time_init = f"{hour_init}:01"
        time_buy = "07:30"

        schedule.every(1).day.at(time_init).do(self.get_current_market)
        schedule.every(1).day.at(time_buy).do(self.buy)
        schedule.every(1).minute.do(self.buy)

def start():
    global job
    job = BTCDailyJob()
    job.start()
