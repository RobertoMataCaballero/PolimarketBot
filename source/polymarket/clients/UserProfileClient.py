""" For fetching user profile information from Polymarket's data API."""
from typing import Protocol, runtime_checkable

import requests

from source.config.debug import is_debug_active
from source.logger.logger import logger
from source.polymarket.constants import TIMEOUT
from source.polymarket.models.activity import Activity, ActivityType

pablo_address = "0xef42fF1f03dE5662F8B07d524FeEf1FB584AC078"
road10k_address = "0x6770bf688b8121331b1c5cfd7723ebd4152545fb"


@runtime_checkable
class UserProfileClientProtocol(Protocol):
    """ A protocol for fetching user profile information from Polymarket's data API."""

    def get_user_activity(self, user_address: str, start: int = None, end: int = None) -> list[Activity]:
        """
        Fetches the user activity for a given user address.

        :param user_address: The address of the user whose profile is to be fetched.
        :param start: Optional integer timestamp for the start of the activity period. Must be used with `end` parameter.
        :param end: Optional integer timestamp for the end of the activity period. Must be used with `start` parameter.
        :return: A list containing user activity information or empty list if not found.
        """


class UserProfileClient(UserProfileClientProtocol):
    """ A client for fetching user profile information from Polymarket's data API."""

    def get_user_activity(self, user_address: str, start: int = None, end: int = None) -> list[Activity]:
        # Validate that start and end parameters are used together
        if (start is None) != (end is None):
            raise ValueError("start and end parameters must both be provided or both be None")

        url = "https://data-api.polymarket.com/activity"

        querystring = {
            "user": user_address,
            "type": ActivityType.TRADE.value
        }

        if start is not None and end is not None:
            querystring["start"] = str(start)
            querystring["end"] = str(end)

        response = requests.request(method="GET",
                                    url=url,
                                    params=querystring,
                                    verify=not is_debug_active,
                                    timeout=TIMEOUT)
        json = response.json()
        if not json:
            return []
        activities: list[Activity] = []
        for activity_json in json:
            activity = Activity.from_dict(activity_json)
            activities.append(activity)
        return activities


def debug():
    """Debug function to test the UserProfileClient."""
    user_profile_client = UserProfileClient()
    user_address = pablo_address
    activities = user_profile_client.get_user_activity(user_address)
    logger.debug(activities)
