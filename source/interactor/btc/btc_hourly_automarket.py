from source.dates.et_timezone import ETDateUtils
from source.interactor.models.auto_market import AutoMarket
from source.logger.logger import logger
from source.polymarket.clients.OrderClient import OrderClient, OrderClientProtocol
from source.polymarket.clients.TokenClient import TokenClient, TokenClientProtocol
from source.polymarket.models.market import Market
from source.polymarket.models.token import Token


class BTCHourlyMarket(AutoMarket):
    def __init__(
            self,
            market: Market,
            token_client: TokenClientProtocol = TokenClient(),
            order_client: OrderClientProtocol = OrderClient(),
            et_date_utils: ETDateUtils = ETDateUtils()
    ):
        super().__init__(
            market=market,
            token_client=token_client,
            order_client=order_client,
            et_date_utils=et_date_utils
        )
        # Precio de auto-venta más bajo para mercados horarios (más corta duración)
        self.autosell_price = 0.52
        self.abandoned_50 = False
        self.is_going_to_flip = False

    def should_buy(self, token: Token) -> bool:
        """
        Lógica conservadora con VENTANA TEMPORAL OPTIMIZADA
        Compra solo en minutos 8-25 - Evita volatilidad inicial y mercado decidido
        RANGO: 35-45¢ (conservador)
        """
        # 🕐 VENTANA TEMPORAL: Solo comprar en minutos 8-25 para mercados horarios
        current_time = self.et_date_utils.get_et_datetime_now()
        current_minute = current_time.minute

        if not (8 <= current_minute <= 25):
            return False  # Fuera de ventana óptima
        
        # Lógica conservadora: comprar el token MÁS BARATO
        least_favourite_token = self.least_favourite_token()
        if token != least_favourite_token:
            return False
            
        # Verificar que no tenemos ya shares
        already_bought = any(share != 0 for share in self.shares.values())
        if already_bought:
            return False
            
        # RANGO CONSERVADOR: 35-45 centavos
        if 0.35 <= token.price <= 0.45:
            return True
            
        return False

    def shares_to_buy(self, token: Token) -> int:
        """SIEMPRE comprar exactamente 5 shares para garantizar auto-venta"""
        return 5
