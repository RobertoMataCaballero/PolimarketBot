from source.dates.et_timezone import get_et_datetime_now
from source.interactor.models.auto_market import AutoMarket
from source.polymarket.models.market import Market
from source.polymarket.models.token import Token


class BTCHourlyMarket(AutoMarket):
    def __init__(self, market: Market):
        super().__init__(market)

    def should_buy(self, token: Token) -> bool:
        minute = get_et_datetime_now().minute
        return False
