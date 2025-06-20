from datetime import datetime
from source.dates.et_timezone import get_et_datetime


def get_datetime_from_iso(iso_date: str) -> datetime:
    # Reemplaza "Z" por la designación de UTC
    return datetime.fromisoformat(iso_date.replace("Z", "+00:00"))

def debug():
    # La cadena de fecha en formato ISO 8601
    iso_date = "2025-06-21T16:00:00Z"
    date = get_datetime_from_iso(iso_date)
    et_date = get_et_datetime(date)
    print("Date:", date, et_date)

debug()