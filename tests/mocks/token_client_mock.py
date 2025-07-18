"""Mock implementation of TokenClient for testing purposes."""
from source.polymarket.clients.TokenClient import TokenClientProtocol
from source.polymarket.type_alias import TokenPrice, TokenId
from tests.mocks.prices import PriceMocks


class TokenClientFixedMock(TokenClientProtocol):
    """Mock implementation of TokenClient that returns a fixed price for testing."""

    def __init__(self, price: TokenPrice = 0.5):
        self.price = price

    def get_price(self, token_id: TokenId, side: str) -> TokenPrice | None:
        """Mock method to return a fixed price for testing."""
        return self.price


class TokenClientInverseMock(TokenClientProtocol):
    """Mock implementation of TokenClient that returns a fixed price for its token and the inverse for the rest."""

    def __init__(self,
                 token_id: TokenId,
                 price: TokenPrice = 0.5):
        """Initialize the mock with a specific token ID to care about and its price"""
        self.token_id = token_id
        self.price = price

    def get_price(self, token_id: TokenId, side: str) -> TokenPrice | None:
        """Mock method to return a fixed price for testing."""
        if token_id != self.token_id:
            return PriceMocks.inverse_price(self.price)
        return self.price
