"""Mock implementation of TokenClient for testing purposes."""
from source.polymarket.clients.TokenClient import TokenClientProtocol
from source.polymarket.type_alias import TokenPrice, TokenId


class TokenClientFixedMock(TokenClientProtocol):
    """Mock implementation of TokenClient that returns a fixed price for testing."""

    def __init__(self, price: TokenPrice = 0.5):
        self.price = price

    def get_price(self, token_id: TokenId, side: str) -> TokenPrice | None:
        """Mock method to return a fixed price for testing."""
        return self.price


class TokenClientAnalysisMock(TokenClientProtocol):
    """Mock implementation of TokenClient for testing purposes."""

    def __init__(self,
                 token_id: TokenId,
                 price: TokenPrice = 0.5,
                 non_matching_price: TokenPrice = 0.5):
        """Initialize the mock with a specific token ID to care about and its price and other token prices."""
        self.token_id = token_id
        self.price = price
        self.non_matching_price = non_matching_price

    def get_price(self, token_id: TokenId, side: str) -> TokenPrice | None:
        """Mock method to return a fixed price for testing."""
        if token_id != self.token_id:
            return self.non_matching_price
        return self.price
