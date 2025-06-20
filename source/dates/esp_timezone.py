from datetime import datetime
import pytz
from source.dates.et_timezone import get_et_datetime

# Spain (ESP)
esp_timezone = pytz.timezone('Europe/Madrid')

def get_esp_datetime(date: datetime) -> datetime:
    return esp_timezone.localize(date)


def debug():
    print("Today      ", datetime.now())
    print("Today ESP  ", get_esp_datetime(datetime.now()))
    print("Today ET   ", get_et_datetime(datetime.now()))

debug()