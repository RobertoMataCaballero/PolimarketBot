from source.dates.et_timezone import get_et_datetime_now

current_event_id = 0
token_up = ""
token_down = ""
already_bought_linear = False
already_bought_flip = False
buy_quantity_linear = 2.0  # $2 dollar
buy_quantity_flip = 1.0  # $1 dollar


def get_current_event_id() -> int:
    hour = get_et_datetime_now().hour
    return current_event_id


def set_current_event_id(event_id: int) -> int:
    global current_event_id
    global token_up
    global token_down
    global already_bought_linear
    global already_bought_flip

    if event_id == current_event_id:
        return current_event_id
    current_event_id = event_id
    token_up = ""
    token_down = ""
    already_bought_linear = False
    already_bought_flip = False

    return current_event_id


def get_price() -> float:
    return 0.0


# Start
def is_near_start() -> bool:
    datetime = get_et_datetime_now()
    if 7 < datetime.minute <= 10:
        return True
    return False


def is_worth_start() -> bool:
    price = get_price()
    if 30 >= price >= 70:
        return True
    return False


def should_buy_start() -> bool:
    if not already_bought_linear and is_near_start() and is_worth_start():
        return True
    return False


def buy_start() -> bool:
    global already_bought_linear
    already_bought_linear = True
    return True


# End
def is_near_end() -> bool:
    datetime = get_et_datetime_now()
    if 51 < datetime.minute <= 55:
        return True
    return False


def is_worth_end() -> bool:
    price = get_price()
    if price > 10 or price < 90:
        return True
    return False


def should_buy_end() -> bool:
    if not already_bought_flip and is_near_end() and is_worth_end():
        return True
    return False


def buy_end() -> bool:
    global already_bought_flip
    already_bought_flip = True
    return True
