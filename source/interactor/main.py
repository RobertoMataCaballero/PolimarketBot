from py_clob_client.clob_types import BalanceAllowanceParams, AssetType

from source.polymarket.client import client

def get_balance():
    params: BalanceAllowanceParams = BalanceAllowanceParams(AssetType.COLLATERAL)
    balance = client.get_balance_allowance(params)

    print(client.get_markets())
    print(client.get_simplified_markets())
    print(client.get_sampling_markets())
    print(client.get_sampling_simplified_markets())

    print(balance)

def get_status():
    status = client.get_ok()
    print("Polymarket status", status)
