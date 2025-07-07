class Token:
    def __init__(self,
                 token_id: str,
                 name: str,
                 price: float = None,
                 winner: str = "false"):
        self.token_id = token_id
        self.name = name
        self.price = price
        if isinstance(winner, bool):
            self.winner: bool = winner
        else:
            self.winner: bool = winner.lower() == "true"

    def __eq__(self, other):
        return self.token_id == other.token_id

    def __str__(self):
        return f"{self.name} - {self.price} - {self.winner} - {self.token_id}"
