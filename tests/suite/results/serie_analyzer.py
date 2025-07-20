from dataclasses import dataclass

from tests.suite.results.auto_market_analyzer import AutoMarketResults


@dataclass
class SerieResult:
    """Results summary for a series of market events."""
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
            return cls(0, 0, 0, 0, 0, 0, 0, 0, 0.0, 0.0, 0.0)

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
        final_money = total_earned - total_spent

        result = cls(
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
