import requests

from source.config.debug import isDebugActive

id_bitcoin_up_or_down_on_june_13 = 26692


def get_event(event_id: int):
    url = "https://gamma-api.polymarket.com/events"
    querystring = {"id": event_id}

    response = requests.request("GET", url, params=querystring, verify=isDebugActive != True)
    json = response.json()[0]
    print(json["id"])
    return json


def debug():
    event = get_event(id_bitcoin_up_or_down_on_june_13)
    print(event)
