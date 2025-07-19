from typing import final

import schedule

from source.logger.logger import logger


class AutoJob:
    def __init__(self):
        self.name = type(self).__name__
        self.is_active = False

    def __str__(self):
        return f"{self.name} - {self.is_active}"

    @final
    def start(self):
        if self.is_active:
            logger.debug(f"{self.name}: Job already started")
            return
        logger.debug(f"{self.name}: Starting jobs")
        self.manual()
        self.schedule()
        logger.debug(f"{self.name}: Jobs started")
        self.is_active = True

    def manual(self):
        return

    def schedule(self):
        _ = schedule.logger  # type: ignore # pylint: disable=unused-variable
        return
