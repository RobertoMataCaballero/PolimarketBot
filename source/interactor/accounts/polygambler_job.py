""" A job for managing PolyGambler account activities. """
from source.interactor.models.AccountAutoJob import AccountJob
from source.polymarket.clients.UserProfileClient import road10k_address

job = None
class PolyGamblerJob(AccountJob):
    """ A job for managing PolyGambler account activities. """
    def __init__(self):
        super().__init__(user_address=road10k_address)

def start():
    global job
    job = PolyGamblerJob()
    job.start()
