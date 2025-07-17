"""Mock implementation of TokenClient for testing purposes."""
from source.polymarket.clients.TokenClient import TokenClientProtocol
from source.polymarket.type_alias import TokenPrice, TokenId


class TokenClientMock(TokenClientProtocol):
    """Mock implementation of TokenClient for testing purposes."""
    def __init__(self, price: TokenPrice = 0.5):
        self.price = price

    def get_price(self, token_id: TokenId, side: str) -> TokenPrice | None:
        """Mock method to return a fixed price for testing."""
        return self.price
