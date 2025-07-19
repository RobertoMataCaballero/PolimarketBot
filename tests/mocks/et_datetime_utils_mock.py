from datetime import datetime

from source.dates.et_timezone import ETDateUtils, et_timezone


class ETDateUtilsMock(ETDateUtils):
    def __init__(self):
        self.year = 2025
        self.month = 10
        self.day = 1
        self.hour = 18
        self.minute = 0
        self.second = 0

    def get_et_datetime_now(self) -> datetime:
        dt = datetime(
            year=self.year,
            month=self.month,
            day=self.day,
            hour=self.hour,
            minute=self.minute,
            second=self.second,
            tzinfo=et_timezone
        )
        return dt

    def set_timestamp(self, timestamp: int):
        """
        Set the mock timestamp to a specific value.

        :param timestamp: The timestamp to set.
        """
        dt = datetime.fromtimestamp(timestamp, tz=et_timezone)
        self.year = dt.year
        self.month = dt.month
        self.day = dt.day
        self.hour = dt.hour
        self.minute = dt.minute
        self.second = dt.second
