# Press Double Shift to search everywhere for classes, files, tool windows, actions, and settings.
from source.interactor.main import get_balance, get_status
from source.polymarket.series import get_series

def startup():
    print("Starting up...")
    #get_status()
    #get_balance()
    get_series()

if __name__ == '__main__':
    startup()

# See PyCharm help at https://www.jetbrains.com/help/pycharm/
