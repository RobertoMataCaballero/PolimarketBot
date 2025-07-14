import calendar
import time

from py_clob_client.clob_types import OrderType, OrderArgs
from py_clob_client.order_builder.constants import BUY, SELL

from source.dates.et_timezone import get_et_datetime_now
from source.logger.logger import logger
from source.polymarket.client import client
from source.polymarket.events import get_event_json
from source.polymarket.series import slug_btc_updown_hourly, get_serie_events

current_event_id = 0
token_up = ""
token_down = ""
price_up = 0.0
price_down = 0.0
already_bought_linear = False
already_bought_flip = False
is_going_to_flip = False
abandoned_50 = False

buy_quantity_linear = 2.0  # $2 dollar
buy_quantity_flip = 1.0  # $1 dollar


def reset():
    global current_event_id
    global token_up
    global token_down
    global price_up
    global price_down
    global already_bought_linear
    global already_bought_flip
    global is_going_to_flip
    global abandoned_50
    current_event_id = 0
    token_up = ""
    token_down = ""
    price_up = 0.0
    price_down = 0.0
    already_bought_linear = False
    already_bought_flip = False
    is_going_to_flip = False
    abandoned_50 = False


def get_current_event_id() -> int:
    global current_event_id
    serie = get_serie_events(slug_btc_updown_hourly)
    datetime = get_et_datetime_now()
    hour_am_pm = f"{datetime.hour % 12 or 12}{datetime.strftime('%p')}"  # e.g., '11PM'
    hour = datetime.hour
    day = datetime.day
    month = calendar.month_name[datetime.month]
    for event in serie:
        is_event_closed = event.get("closed") is True
        is_event_archived = event.get("archived") is True
        if is_event_closed or is_event_archived:
            continue
        event_title: str | None = event.get("title")
        event_id: str | None = event.get("id")
        expected_title = f"{month} {day}, {hour_am_pm}"
        if expected_title in event_title:
            return set_current_event(event)
    # Not found
    current_event_id = 0
    return 0


def set_current_event(event) -> int:
    global current_event_id
    global token_up
    global token_down
    global price_up
    global price_down
    global already_bought_linear
    global already_bought_flip
    global is_going_to_flip
    global abandoned_50

    event_id: str | None = event.get("id")
    title: str = event["title"]

    if event_id == current_event_id:
        return current_event_id
    reset()
    current_event_id = event_id
    event_from_endpoint = get_event_json(event_id)
    if not event_from_endpoint:
        reset()
        return current_event_id
    condition_id = event_from_endpoint["markets"][0]["conditionId"]
    market = client.get_market(condition_id)
    tokens = market["tokens"]
    token_up = tokens[0]["token_id"]
    token_down = tokens[1]["token_id"]
    time.sleep(1)  # Pauses execution for 1 second
    get_prices()
    logger.debug(f"Current event id: {current_event_id}, title: {title}, tokens: {token_up}, {token_down}")

    return current_event_id


def get_prices():
    if current_event_id == 0:
        return
    global price_up
    global price_down
    price_up = get_price(token_up)
    price_down = get_price(token_down)
    check_50_abandoned()


def get_price(token: str) -> float:
    price: float = float(client.get_price(token, side=SELL)["price"])
    return round(price * 100, 3)


def get_winning_token() -> str:
    if price_up > price_down:
        return token_up
    return token_down


def get_winning_price() -> float:
    if price_up > price_down:
        return price_up
    return price_down


def get_losing_token() -> str:
    if price_up > price_down:
        return token_down
    return token_up


def get_losing_price() -> float:
    if price_up > price_down:
        return price_down
    return price_up


def check_50_abandoned():
    global abandoned_50
    global is_going_to_flip
    winning_price = get_winning_price()

    if abandoned_50 and (50 < winning_price < 55) and not is_going_to_flip:
        is_going_to_flip = True
        logger.debug(f"Possible flip at price {winning_price}")
        print_prices(refresh_prices=False)
        return

    if winning_price > 60:
        abandoned_50 = True
        return


def buy_job():
    if current_event_id == 0:
        return
    datetime = get_et_datetime_now()
    minute = datetime.minute
    if minute >= 59 or minute <= 2:
        return
    get_prices()
    if should_buy_start():
        buy_start()
    if should_buy_end():
        buy_end()


def print_prices(refresh_prices: bool = True):
    if refresh_prices:
        get_prices()
    logger.debug(f"Price up: {price_up} - Price down: {price_down}")
    logger.debug(f"Token up: {token_up} - Token down: {token_down}")


# Start
def is_near_start() -> bool:
    datetime = get_et_datetime_now()
    if 3 < datetime.minute <= 10:
        return True
    return False


def is_worth_start() -> bool:
    price = get_winning_price()
    if price >= 62:
        return True
    return False


def should_buy_start() -> bool:
    return False
    if not already_bought_linear and is_near_start() and is_worth_start():
        return True
    return False


def buy_start() -> bool:
    token = get_winning_token()
    price = get_winning_price()
    global already_bought_linear
    already_bought_linear = True
    logger.debug(f"Bought winning at {price} at {get_et_datetime_now().minute}, token {token}")
    buy_price = price / 100
    size = round((buy_quantity_linear * 100) / price, 0) + 1
    order_args = OrderArgs(
        price=buy_price,
        size=size,
        side=BUY,
        token_id=token,  # Token ID you want to purchase goes here.
    )
    signed_order = client.create_order(order_args)

    try:
        ## Fill and Kill (FAK) Order
        resp = client.post_order(signed_order, OrderType.FAK)
        logger.debug(f"Order response: {resp}")
    except Exception as e:
        logger.debug(f"Error posting order: {e}")
        already_bought_linear = False
        return False
    return True


# End
def is_near_end() -> bool:
    datetime = get_et_datetime_now()
    if 10 < datetime.minute <= 20:
        return True
    if 51 < datetime.minute <= 55:
        return True
    return False


def is_worth_end() -> bool:
    price = get_losing_price()
    if price <= 16:
        return True
    return False


def should_buy_end() -> bool:
    return False
    if not already_bought_flip and is_going_to_flip and is_worth_end():
        return True
    return False


def buy_end() -> bool:
    token = get_losing_token()
    price = get_losing_price()
    global already_bought_flip
    already_bought_flip = True
    logger.debug(f"Bought losing at {price} at {get_et_datetime_now().minute}, token {token}")

    buy_price = price / 100
    size = round((buy_quantity_flip * 100) / price, 0) + 1
    order_args = OrderArgs(
        price=buy_price,
        size=size,
        side=BUY,
        token_id=token,  # Token ID you want to purchase goes here.
    )
    signed_order = client.create_order(order_args)

    try:
        ## Fill and Kill (FAK) Order
        resp = client.post_order(signed_order, OrderType.FAK)
        logger.debug(resp)
    except Exception as e:
        logger.error(f"Error posting order: {e}")
        already_bought_flip = False
        return False
    return True


def debug():
    get_current_event_id()
    logger.debug(f"Current event id: {current_event_id}")
