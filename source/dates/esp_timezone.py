from datetime import datetime

import pytz

from source.dates.et_timezone import get_et_datetime, get_et_datetime_now
from source.logger.logger import logger

# Spain (ESP)
esp_timezone = pytz.timezone('Europe/Madrid')


def get_esp_datetime(date: datetime) -> datetime:
    if date.tzinfo is not None: # Convert from the current timezone to Spain Time
        return date.astimezone(esp_timezone)
    else: # Localize naive datetime to Spain Time
        return esp_timezone.localize(date)


def get_local_et_12pm_hour_string() -> str:
    specific_et_time = get_et_datetime_now().replace(hour=12, minute=0, second=0, microsecond=0)
    specific_et_time = get_esp_datetime(specific_et_time)
    hour = specific_et_time.strftime("%H")
    return hour


def debug():
    logger.debug(f"Today: {datetime.now()}")
    logger.debug(f"Today ESP: {get_esp_datetime(datetime.now())}")
    logger.debug(f"Today ET: {get_et_datetime(datetime.now())}")
