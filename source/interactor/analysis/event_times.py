from datetime import datetime, date, timedelta
from typing import NamedTuple
import re
from source.dates.et_timezone import et_timezone, ETDateUtils
from source.logger.logger import logger


class EventTimes(NamedTuple):
    """NamedTuple to hold event times."""
    start: datetime
    end: datetime


def get_event_times_from_string(event_string: str) -> EventTimes | None:
    """
    Extract datetime from event string and return EventTimes with extracted time and one hour before.

    Args:
        event_string: String containing date and time information

    Returns:
        EventTimes with extracted datetime and one hour before, both in ET timezone
    """
    # Pattern to match different date/time formats
    patterns = [
        # "Bitcoin Up or Down – May 29 (7 AM ET Candle)"
        r'([A-Za-z]+)\s+(\d{1,2})\s*\(\s*(\d{1,2})\s+(AM|PM)\s+ET',
        # "Bitcoin Up or Down - June 3, 10 AM ET"
        r'([A-Za-z]+)\s+(\d{1,2}),\s*(\d{1,2})\s+(AM|PM)\s+ET',
        # "Bitcoin Up or Down - July 26, 6PM ET" (no space between number and AM/PM)
        r'([A-Za-z]+)\s+(\d{1,2}),\s*(\d{1,2})(AM|PM)\s+ET'
    ]

    current_year = datetime.now().year

    for pattern in patterns:
        match = re.search(pattern, event_string)
        if match:
            month_name = match.group(1)
            day = int(match.group(2))
            hour = int(match.group(3))
            am_pm = match.group(4)

            # Convert month name to number
            month_map = {
                'january': 1, 'february': 2, 'march': 3, 'april': 4,
                'may': 5, 'june': 6, 'july': 7, 'august': 8,
                'september': 9, 'october': 10, 'november': 11, 'december': 12
            }

            month = month_map.get(month_name.lower())
            if not month:
                continue

            # Convert to 24-hour format
            if am_pm.upper() == 'PM' and hour != 12:
                hour += 12
            elif am_pm.upper() == 'AM' and hour == 12:
                hour = 0

            # Create datetime and localize to ET
            event_datetime = datetime(current_year, month, day, hour, 0)
            event_datetime_et = et_timezone.localize(event_datetime)

            # Get one hour before
            hour_before_et = event_datetime_et + timedelta(hours=1, minutes=1)

            return EventTimes(event_datetime_et, hour_before_et)

    return None


def get_event_times_hourly(end_date: datetime) -> EventTimes:
    """
    Get time periods for hourly events.

    Args:
        end_date: End date in ET timezone

    Returns:
        EventTimes with two datetime objects in ET timezone:
        - day_before: Day before at 12:00 PM ET
        - same_day: Same day at 12:00 PM ET
    """

    # Set ET timezone for the event date
    end_date_et = ETDateUtils.get_et_datetime(end_date)

    # Get datetime one hour before
    start_date = end_date_et - timedelta(hours=1)
    start_date_et = ETDateUtils.get_et_datetime(start_date)

    return EventTimes(start_date_et, end_date_et)


def get_event_times_daily(end_date: date) -> EventTimes:
    """
    Get time periods for daily events.

    Args:
        end_date: End date in ET timezone

    Returns:
        EventTimes with two datetime objects in ET timezone:
        - day_before: Day before at 12:00 PM ET
        - same_day: Same day at 12:00 PM ET
    """

    # Convert date to datetime at 12:00 PM
    same_day = datetime(end_date.year, end_date.month, end_date.day, 12, 0)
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
