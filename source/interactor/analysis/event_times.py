from datetime import datetime, date, timedelta
from typing import NamedTuple

from source.dates.et_timezone import et_timezone
from source.logger.logger import logger


class EventTimes(NamedTuple):
    first_day: datetime
    last_day: datetime


def get_event_times_daily(event_date: date) -> EventTimes:
    """
    Get time periods for daily events.

    Args:
        event_date: Date in ET timezone

    Returns:
        EventTimes with two datetime objects in ET timezone:
        - day_before: Day before at 12:00 PM ET
        - same_day: Same day at 12:00 PM ET
    """

    # Convert date to datetime at 12:00 PM
    same_day = datetime(event_date.year, event_date.month, event_date.day, 12, 0)
    same_day_et = et_timezone.localize(same_day)

    # Get the day before at 12:00 PM
    day_before = same_day - timedelta(days=1)
    day_before_et = et_timezone.localize(day_before)

    return EventTimes(day_before_et, same_day_et)


def debug():
    event_date = date(2023, 1, 1)
    day_before, same_day = get_event_times_daily(event_date)
    logger.debug(f"Event date: {event_date}")
    logger.debug(f"Day before: {day_before}")
    logger.debug(f"Same day: {same_day}")
