from dataclasses import dataclass, field
from datetime import datetime

from source.polymarket.type_alias import TokenPrice

PRICE_LIMIT_BORDERS: set[int] = {0, 5, 10, 20, 30, 40, 50, 60, 70, 80, 90, 95, 98, 100}

type TimeStamp = int
type Times = list[TimeStamp]


@dataclass
class HistoricPrice:
    """
    Represents a historic price with an associated timestamp.
    """
    price: TokenPrice
    timestamp: TimeStamp
    datetime: datetime = field(init=False)  # Automatically set after initialization

    def __post_init__(self):
        self.datetime = datetime.fromtimestamp(self.timestamp)


type EventHistoricPrice = list[HistoricPrice]
type SerieHistoricPrice = list[EventHistoricPrice]


@dataclass
class AutoMarketResults:
    """
    Results for testing the AutoMarket.
    """
    is_worth: bool = False
    are_shares_bought: bool = True
    shares_bought: float = 0.0
    shares_sold: float = 0.0
    money_spent: float = 0.0
    money_earned: float = 0.0
    price_limit_borders_passed: set[int] = field(default_factory=lambda: PRICE_LIMIT_BORDERS.copy())
    is_worth_selling: bool = True
    is_worth_waiting: bool = True
    number_of_flips: int = 0
    number_of_50_equalize: int = 0


@dataclass
class SerieResult:
    """Results summary for a series of market events."""
    events: int
    events_with_shares_bought: int
    events_with_worth_selling: int
    events_with_worth_waiting: int
    total_flips: int
    total_equalize: int
    events_with_flips: int
    events_with_50_equalize: int
    events_worth: int
    total_spent: float
    total_earned: float
    final_money: float

    @classmethod
    def from_results(cls, results: list[AutoMarketResults]) -> 'SerieResult':
        """Create SerieResults from a list of AutoMarketResults."""
        if not results:
            return cls(
                events=0,
                events_with_shares_bought=0,
                events_with_worth_selling=0,
                events_with_worth_waiting=0,
                total_flips=0,
                total_equalize=0,
                events_with_flips=0,
                events_with_50_equalize=0,
                events_worth=0,
                total_spent=0.0,
                total_earned=0.0,
                final_money=0.0
            )

        events = len(results)
        events_with_shares_bought = sum(1 for result in results if result.are_shares_bought)
        events_with_worth_selling = sum(1 for result in results if result.is_worth_selling)
        events_with_worth_waiting = sum(1 for result in results if result.is_worth_waiting)
        total_flips = sum(result.number_of_flips for result in results)
        total_equalize = sum(result.number_of_50_equalize for result in results)
        events_with_flips = sum(1 for result in results if result.number_of_flips > 0)
        events_with_50_equalize = sum(1 for result in results if result.number_of_50_equalize > 0)
        events_worth = sum(1 for result in results if result.is_worth)
        total_spent = round(sum(result.money_spent for result in results), 2)
        total_earned = round(sum(result.money_earned for result in results), 2)
        final_money = round(total_earned - total_spent, 2)

        result = cls(
            events=events,
            events_with_shares_bought=events_with_shares_bought,
            events_with_worth_selling=events_with_worth_selling,
            events_with_worth_waiting=events_with_worth_waiting,
            total_flips=total_flips,
            total_equalize=total_equalize,
            events_with_flips=events_with_flips,
            events_with_50_equalize=events_with_50_equalize,
            events_worth=events_worth,
            total_spent=total_spent,
            total_earned=total_earned,
            final_money=final_money
        )
        return result
