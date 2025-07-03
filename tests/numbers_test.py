def test_number_between_range():
    number_between_range(50.0, 50, 55)
    number_between_range(55.0, 50, 55)
    number_between_range(51.0, 50, 55)
    number_between_range(54.0, 50, 55)


def test_number_between_50_55():
    number_between_50_55(51.0)
    number_between_50_55(52.0)
    number_between_50_55(53.0)
    number_between_50_55(54.0)


def number_between_range(number: float, minimum: float, maximum: float):
    is_in_range = minimum <= number <= maximum
    assert is_in_range


def number_between_50_55(number: float):
    is_in_range = 50 < number < 55
    assert is_in_range
