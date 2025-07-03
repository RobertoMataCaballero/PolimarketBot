from tests import btc_hourly_test, numbers_test


def launch_tests():
    print("Launching tests...")
    btc_hourly_test.launch_tests()
    numbers_test.launch_tests()


if __name__ == '__main__':
    launch_tests()
