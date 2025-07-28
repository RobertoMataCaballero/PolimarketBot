import concurrent.futures
import time
from typing import final

import schedule
from py_clob_client.clob_types import OrderArgs, OrderType
from py_clob_client.order_builder.constants import BUY, SELL

from source.config.debug import is_test
from source.dates.et_timezone import ETDateUtils
from source.interactor.models.auto_job import AutoJob
from source.logger.logger import logger
from source.polymarket.clients.OrderClient import OrderClientProtocol, OrderClient
from source.polymarket.clients.UserProfileClient import UserProfileClientProtocol, UserProfileClient
from source.polymarket.models.activity import Activity, ActivityType
from source.polymarket.type_alias import TokenPrice


class AccountJob(AutoJob):
    def __init__(self,
                 user_address: str,
                 et_date_utils: ETDateUtils = ETDateUtils(),
                 user_profile_client: UserProfileClientProtocol = UserProfileClient(),
                 order_client: OrderClientProtocol = OrderClient(),
                 autosell_price: TokenPrice = 0.95):
        super().__init__()
        self.user_address = user_address
        self.et_date_utils = et_date_utils
        self.user_profile_client = user_profile_client
        self.order_client = order_client
        self.last_visit_datetime = et_date_utils.get_et_datetime_now()
        self.autosell_price: TokenPrice = autosell_price

    def manual(self):
        self.last_visit_datetime = self.et_date_utils.get_et_datetime_now()

    def schedule(self):
        schedule.every(1).minute.do(self.refresh_activity)

    @final
    def refresh_activity(self):
        start = self.last_visit_datetime
        end = self.et_date_utils.get_et_datetime_now()
        self.last_visit_datetime = end
        start_timestamp = int(start.timestamp())
        end_timestamp = int(end.timestamp())
        activities = self.user_profile_client.get_user_activity(
            user_address=self.user_address,
            start=start_timestamp,
            end=end_timestamp
        )
        if not activities:
            return

        for activity in activities:
            self.process(activity)

    @final
    def process(self, activity: Activity):
        if activity.type != ActivityType.TRADE:
            return
        self.trade(activity)

    @final
    def trade(self, activity: Activity):
        size = self.size_equivalent(activity)
        args = OrderArgs(
            token_id=activity.token_id,
            price=activity.price + 0.01,  # Add a small buffer to avoid slippage
            size=size,
            side=activity.side
        )
        self.launch_order(args)

    def size_equivalent(self, activity: Activity) -> int:
        return 10

    @final
    def launch_order(self, order_args: OrderArgs, order_type: OrderType = OrderType.GTC):
        order = self.order_client.create_order(order_args)

        try:
            self.order_client.post_order(order, order_type=order_type)
            if order_args.side == BUY:
                # Launch auto-sell in separate thread
                with concurrent.futures.ThreadPoolExecutor() as executor:
                    executor.submit(self._place_auto_sell_order, order_args)
        except Exception as e:
            logger.error(f"Tried {order_type} {order_args.side} {order_args.size} at {order_args.price}, token {order_args.token_id}")
            logger.error(f"Error posting order: {e}")
            # Workaround for the case where the order is posted but an error is returned
            # Possible bug at py-clob-client
            if order_args.side == BUY:
                # Launch auto-sell in separate thread
                with concurrent.futures.ThreadPoolExecutor() as executor:
                    executor.submit(self._place_auto_sell_order, order_args)

    @final
    def _place_auto_sell_order(self, order_args: OrderArgs):
        if not is_test():
            time.sleep(10)  # Wait a moment before placing sell order
        order_args.side = SELL
        order_args.price = self.autosell_price
        self.launch_order(order_args, order_type=OrderType.GTC)
