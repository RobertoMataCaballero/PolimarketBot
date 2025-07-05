from datetime import datetime

import pytz

from source.dates.et_timezone import get_et_datetime
from source.logger.logger import logger

# Spain (ESP)
esp_timezone = pytz.timezone('Europe/Madrid')


def get_esp_datetime(date: datetime) -> datetime:
    if date.tzinfo is not None: # Convert from the current timezone to Spain Time
        return date.astimezone(esp_timezone)
    else: # Localize naive datetime to Spain Time
        return esp_timezone.localize(date)


def debug():
    logger.debug(f"Today: {datetime.now()}")
    logger.debug(f"Today ESP: {get_esp_datetime(datetime.now())}")
    logger.debug(f"Today ET: {get_et_datetime(datetime.now())}")
