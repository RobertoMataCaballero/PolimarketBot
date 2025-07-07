class Token:
    def __init__(self,
                 token_id: str,
                 name: str,
                 price: float = None,
                 winner: str = "false"):
        self.token_id = token_id
        self.name = name
        self.price = price
        self.winner = winner.lower() == "true"

    def __eq__(self, other):
        return self.token_id == other.token_id

    def __str__(self):
        return f"Token {self.name} - {self.price} - {self.winner}"
