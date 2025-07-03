from tests import btc_hourly, numbers_tests


def launch_tests():
    print("Launching tests...")
    btc_hourly.launch_tests()
    numbers_tests.launch_tests()


if __name__ == '__main__':
    launch_tests()
