import requests

from source.config.debug import isDebugActive

def get_series():
    url = "https://gamma-api.polymarket.com/series"
    slug_russia_ukraine_ceasefire = "russia-x-ukraine-ceasefire"
    slug_btc_updown_hourly = "slug=btc-up-or-down-hourly"
    querystring = {"slug": slug_russia_ukraine_ceasefire}

    response = requests.request("GET", url, params=querystring, verify=isDebugActive != True)
    json = response.json()[0]
    print(json["id"])