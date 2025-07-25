from dataclasses import dataclass
from enum import Enum

from source.polymarket.type_alias import ConditionId, TokenId, TokenPrice


class ActivityType(Enum):
    """Enum for Polymarket activity types."""
    TRADE = "TRADE"
    SPLIT = "SPLIT"
    MERGE = "MERGE"
    REDEEM = "REDEEM"
    REWARD = "REWARD"
    CONVERSION = "CONVERSION"


@dataclass
class Activity:
    """Dataclass representing a Polymarket activity."""

    timestamp: int
    market_condition_id: ConditionId
    type: ActivityType
    size: int
    price: TokenPrice
    token_id: TokenId
    side: str

    @classmethod
    def from_dict(cls, data: dict) -> 'Activity':
        """Create an Activity instance from dictionary/JSON data."""
        type = data.get("type")
        if type and isinstance(type, str):
            type = type.upper()
        price = data.get("price")
        if price and not isinstance(price, float):
            price = float(price)
        if price:
            price = round(price, 3)
        return cls(
            timestamp=data.get("timestamp"),
            market_condition_id=data.get("conditionId"),
            type=ActivityType(type),
            size=data.get("size"),
            price=price,
            token_id=data.get("asset"),
            side=data.get("side")
        )
