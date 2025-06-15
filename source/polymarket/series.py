import requests

from source.config.debug import isDebugActive

def get_series():
    url = "https://gamma-api.polymarket.com/series"

    querystring = {"slug": "russia-x-ukraine-ceasefire"}

    response = requests.request("GET", url, params=querystring, verify=isDebugActive != True)
    json = response.json()[0]
    print(json["id"])