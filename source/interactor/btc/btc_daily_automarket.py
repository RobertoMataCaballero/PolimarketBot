"""BTCDailyMarket is an auto market for BTC daily trading."""
from source.interactor.models.auto_market import AutoMarket
from source.polymarket.models.token import Token


class BTCDailyMarket(AutoMarket):
    """BTCDailyMarket is an auto market for BTC daily trading."""

    def should_buy(self, token: Token) -> bool:
        least_favourite_token = self.least_favourite_token()  # Comprar el MÁS BARATO
        if token != least_favourite_token:
            return False
        already_bought = any(share != 0 for share in self.shares.values())
        if already_bought:
            return False
        # Rangos más conservadores - menos riesgo
        if token.price < 0.45 and token.price > 0.35:  # Entre 35 y 45 centavos
            return True
        return False

    def shares_to_buy(self, token: Token) -> int:
        """SIEMPRE comprar exactamente 5 shares para garantizar auto-venta"""
        return 5
