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


def test_round_number():
    assert round_number(51.1111, 0) == 51.0
    assert round_number(51.1111, 1) == 51.1
    assert round_number(51.1111, 2) == 51.11
    assert round_number(51.1111, 3) == 51.111
    assert round_number(51.1111, 4) == 51.1111
    assert round_number(51.1111, 5) == 51.1111

    assert round_number(51.8888, 0) == 52.0
    assert round_number(51.8888, 1) == 51.9
    assert round_number(51.8888, 2) == 51.89
    assert round_number(51.8888, 3) == 51.889
    assert round_number(51.8888, 4) == 51.8888
    assert round_number(51.8888, 5) == 51.8888


def test_string_to_float():
    string = "51.1111"
    assert isinstance(string, str)
    assert float(string) == 51.1111


def test_int_to_float():
    integer = 51
    assert isinstance(integer, int)
    assert float(integer) == 51.0


def test_float_to_float():
    number = 51.1111
    assert isinstance(number, float)
    assert float(number) == 51.1111


def number_between_range(number: float, minimum: float, maximum: float):
    is_in_range = minimum <= number <= maximum
    assert is_in_range


def number_between_50_55(number: float):
    is_in_range = 50 < number < 55
    assert is_in_range


def round_number(number: float, decimals: int):
    return round(number, decimals)
