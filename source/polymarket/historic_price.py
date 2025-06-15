import requests
from source.config.debug import isDebugActive

def get_historic_prices():
    url = "https://clob.polymarket.com/prices-history"

    token_id = "51535982542967505498689002177727296606573523102415738335004975800591736848483"
    start = "1750010400" # unix timestamp
    end = "1750014000" # unix timestamp
    querystring = {"startTs":start,"endTs":end,"market":token_id,"interval":"1h"}

    response = requests.request("GET", url, params=querystring, verify=isDebugActive != True)
    json = response.json()
    history = json["history"]

    print(history)