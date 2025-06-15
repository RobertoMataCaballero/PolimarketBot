from py_clob_client.clob_types import BalanceAllowanceParams, AssetType

from source.polymarket.client import client

def get_balance():
    params: BalanceAllowanceParams = BalanceAllowanceParams(AssetType.COLLATERAL)
    #balance = client.get_balance_allowance(params)

    #print(client.get_markets())
    #print(client.get_simplified_markets())
    #print(client.get_sampling_markets())
    #print(client.get_sampling_simplified_markets())
    #client.get_market_trades_events(condition_id="0x2791Bca1f2de4661ED88A30C99A7a9449Aa84174")
    #client.get_market(condition_id="0x8ee2f1640386310eb5e7ffa596ba9335f2d324e303d21b0dfea6998874445791")
    market = client.get_market(condition_id="0xee97fb93650b9c40d294239b9a561808a2218665e07297efce0dc6f47910679e")
    print(market)

def get_status():
    status = client.get_ok()
    print("Polymarket status", status)
