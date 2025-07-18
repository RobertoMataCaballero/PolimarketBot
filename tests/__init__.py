from tests import numbers_test
from tests.jobs import btc_hourly_test
from source.logger.logger import logger


def launch_tests():
    logger.debug("Launching tests...")
    btc_hourly_test.launch_tests()
    numbers_test.launch_tests()


if __name__ == '__main__':
    launch_tests()
