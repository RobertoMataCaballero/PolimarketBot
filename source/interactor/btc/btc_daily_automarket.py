"""BTCDailyMarket is an auto market for BTC daily trading."""
from source.interactor.models.auto_market import AutoMarket
from source.polymarket.models.token import Token


class BTCDailyMarket(AutoMarket):
    """BTCDailyMarket is an auto market for BTC daily trading."""

    def should_buy(self, token: Token) -> bool:
        favourite_token = self.favourite_token()
        if token != favourite_token:
            return False
        already_bought = self.shares[favourite_token.token_id] > 0
        if already_bought:
            return False
        if token.price > 0.63:
            return True
        return False
