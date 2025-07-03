import unittest

def test_launch_tests():
    print("Numbers tests...")
    test_number_between_range(50.0, 50, 55)
    test_number_between_50_55(53)

def test_number_between_range(number: float, minimum: float, maximum: float):
    is_in_range = minimum <= number <= maximum
    assert is_in_range

def test_number_between_50_55(number: float):
    is_in_range = 50 < number < 55
    assert is_in_range