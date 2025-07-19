from datetime import datetime

from source.dates.et_timezone import ETDateUtils
from source.logger.logger import logger


def get_datetime_from_iso(iso_date: str) -> datetime:
    # Replace "Z" with the UTC designation
    return datetime.fromisoformat(iso_date.replace("Z", "+00:00"))


def debug():
    # The date string in ISO 8601 format
    iso_date = "2025-06-21T16:00:00Z"
    date = get_datetime_from_iso(iso_date)
    et_date = ETDateUtils.get_et_datetime(date)
    logger.debug(f"Date: {date} {et_date}")
