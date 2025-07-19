import calendar
from datetime import datetime, timedelta
from datetime import date as date_type  # Added date_type import for clarity

import pytz

from source.logger.logger import logger

# Eastern Time (ET)
et_timezone = pytz.timezone('US/Eastern')


class ETDateUtils:
    @staticmethod
    def get_et_datetime(date: datetime) -> datetime:
        if date.tzinfo is not None: # Convert from the current timezone to Eastern Time
            return date.astimezone(et_timezone)
        else: # Localize naive datetime to Eastern Time
            return et_timezone.localize(date)

    @staticmethod
    def get_et_datetime_now() -> datetime:
        datetime_et = datetime.now(et_timezone)
        return datetime_et

    @staticmethod
    def get_et_date_tomorrow() -> date_type:
        datetime_et = datetime.now(et_timezone)
        tomorrow_et = datetime_et + timedelta(days=1)
        return tomorrow_et.date()

    @staticmethod
    def is_past_noon_et() -> bool:
        datetime_et = ETDateUtils.get_et_datetime_now()
        return datetime_et.hour >= 12

    @staticmethod
    def get_et_date_for_dailies() -> date_type:
        datetime_et = ETDateUtils.get_et_datetime_now()
        if ETDateUtils.is_past_noon_et():
            return ETDateUtils.get_et_date_tomorrow()
        else:
            return datetime_et.date()

    @staticmethod
    def get_et_day_for_dailies() -> int:
        date = ETDateUtils.get_et_date_for_dailies()
        return date.day

    @staticmethod
    def get_et_monthname_for_dailies() -> str:
        date = ETDateUtils.get_et_date_for_dailies()
        return calendar.month_name[date.month]

    @staticmethod
    def get_et_day_month_for_dailies() -> str:
        day = ETDateUtils.get_et_day_for_dailies()
        month = ETDateUtils.get_et_monthname_for_dailies()
        formated = f"{month} {day}"
        return formated


def debug():
    logger.debug(f"Today: {datetime.now()}")
    logger.debug(f"Today ET: {ETDateUtils.get_et_datetime_now()}")
    logger.debug(f"Tomorrow ET: {ETDateUtils.get_et_date_tomorrow()}")
    logger.debug(f"ET past 12:00?: {'Yes' if ETDateUtils.is_past_noon_et() else 'No'}")
    bet_date = ETDateUtils.get_et_date_for_dailies()
    logger.debug(f"So for bets we use {bet_date}, day {bet_date.day}, month {calendar.month_name[bet_date.month]} ({bet_date.month}), year {bet_date.year}")
