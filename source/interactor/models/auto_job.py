import schedule

from source.logger.logger import logger


class AutoJob:
    def __init__(self, name: str):
        self.name = name

    def start(self):
        logger.debug(f"{self.name}: Starting jobs")
        self.manual()
        self.schedule()
        logger.debug(f"{self.name}: Jobs started")

    def manual(self):
        return

    def schedule(self):
        var = schedule.logger
        return
