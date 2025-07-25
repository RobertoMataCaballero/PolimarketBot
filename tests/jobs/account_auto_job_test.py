"""Tests for the AccountAutoJob class."""
from source.interactor.models.AccountAutoJob import AccountJob
from tests.mocks.et_datetime_utils_mock import ETDateUtilsMock
from tests.mocks.user_profile_client import UserProfileClientMock


def test_account_auto_job_start():
    """Test the start method of AccountAutoJob."""
    et_dateutils = ETDateUtilsMock()
    job = AccountJob(user_address="sample",
                     et_date_utils=et_dateutils)

    job.start()
    assert job.last_visit_datetime == et_dateutils.get_et_datetime_now()

def test_account_auto_job_refresh():
    """Test the refresh_activity method of AccountAutoJob."""
    et_dateutils = ETDateUtilsMock()
    user_profile_client = UserProfileClientMock()
    job = AccountJob(user_address="sample",
                     et_date_utils=et_dateutils,
                     user_profile_client=user_profile_client)

    job.start()

    et_dateutils.minute = 5
    previous_visit = job.last_visit_datetime

    job.refresh_activity()
    assert job.last_visit_datetime == et_dateutils.get_et_datetime_now()
    assert previous_visit < job.last_visit_datetime
