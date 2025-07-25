"""A mock client for fetching user profile information from Polymarket's data API for testing purposes."""
from source.polymarket.clients.UserProfileClient import UserProfileClientProtocol
from source.polymarket.models.activity import Activity


class UserProfileClientMock(UserProfileClientProtocol):
    """ A mock client for fetching user profile information from Polymarket's data API for testing purposes. """
    def __init__(self, activities: list[Activity] = []):
        """
        Initialize the mock client with a predefined list of activities.

        :param activities: A list of Activity objects to return when get_user_activity is called.
        """
        self.activities = activities

    def get_user_activity(self, user_address: str, start: int = None, end: int = None) -> list[Activity]:
        return self.activities
