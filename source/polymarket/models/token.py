from source.polymarket.constants import WINNER_PRICE, LOSER_PRICE
from source.polymarket.type_alias import TokenId, TokenPrice


class Token:
    """Token class representing a market token with its attributes and methods."""
    def __init__(self,
                 token_id: TokenId,
                 name: str,
                 price: TokenPrice = 0.5,
                 winner: str = "false"):
        self.token_id = token_id
        self.name = name
        self.price: TokenPrice = round(float(price), 3)
        """ The `price` attribute is expected to be a float value between 0 and 1 (e.g., 0.33)."""

        if isinstance(winner, bool):
            self.winner: bool = winner
        else:
            self.winner: bool = winner.lower() == "true"

    def __eq__(self, other):
        return self.token_id == other.token_id

    def __str__(self):
        if self.price in (WINNER_PRICE, LOSER_PRICE):
            price = int(round(self.price, 0))
            currency = "$"
        else:
            price = round(self.price * 100, 1)
            currency = "¢"
        return f"{self.name} - {price}{currency} - {self.winner} - {self.token_id}"
