import calendar
from datetime import datetime, timedelta

import pytz

from source.logger.logger import logger

# Eastern Time (ET)
et_timezone = pytz.timezone('US/Eastern')


def get_et_datetime(date: datetime) -> datetime:
    if date.tzinfo is not None: # Convert from the current timezone to Eastern Time
        return date.astimezone(et_timezone)
    else: # Localize naive datetime to Eastern Time
        return et_timezone.localize(date)


def get_et_datetime_now() -> datetime:
    datetime_et = datetime.now(et_timezone)
    return datetime_et


def get_et_date_tomorrow() -> datetime.date:
    datetime_et = datetime.now(et_timezone)
    tomorrow_et = datetime_et + timedelta(days=1)
    return tomorrow_et.date()


def is_past_noon_et() -> bool:
    datetime_et = get_et_datetime_now()
    return datetime_et.hour >= 12


def get_et_date_for_dailies() -> datetime.date:
    datetime_et = get_et_datetime_now()
    if is_past_noon_et():
        return get_et_date_tomorrow()
    else:
        return datetime_et.date()


def get_et_day_for_dailies() -> int:
    date = get_et_date_for_dailies()
    return date.day


def get_et_monthname_for_dailies() -> str:
    date = get_et_date_for_dailies()
    return calendar.month_name[date.month]


def get_et_day_month_for_dailies() -> str:
    day = get_et_day_for_dailies()
    month = get_et_monthname_for_dailies()
    formated = f"{month} {day}"
    return formated


def debug():
    logger.debug(f"Today: {datetime.now()}")
    logger.debug(f"Today ET: {get_et_datetime_now()}")
    logger.debug(f"Tomorrow ET: {get_et_date_tomorrow()}")
    logger.debug(f"ET past 12:00?: {'Yes' if is_past_noon_et() else 'No'}")
    bet_date = get_et_date_for_dailies()
    logger.debug(f"So for bets we use {bet_date}, day {bet_date.day}, month {calendar.month_name[bet_date.month]} ({bet_date.month}), year {bet_date.year}")
