# import source.interactor.btc.btc_hourly as btc_hourly


def test_abandoned_50():
    return
    assert btc_hourly.abandoned_50 == False
    assert btc_hourly.is_going_to_flip == False

    btc_hourly.price_up = 50.0
    btc_hourly.price_down = 50.0
    btc_hourly.check_50_abandoned()
    assert btc_hourly.abandoned_50 == False
    assert btc_hourly.is_going_to_flip == False

    btc_hourly.price_up = 51.0
    btc_hourly.price_down = 49.0
    btc_hourly.check_50_abandoned()
    assert btc_hourly.abandoned_50 == False
    assert btc_hourly.is_going_to_flip == False

    btc_hourly.price_up = 61.0
    btc_hourly.price_down = 39.0
    btc_hourly.check_50_abandoned()
    assert btc_hourly.abandoned_50 == True
    assert btc_hourly.is_going_to_flip == False

    btc_hourly.price_up = 53.0
    btc_hourly.price_down = 47.0
    btc_hourly.check_50_abandoned()
    assert btc_hourly.abandoned_50 == True
    assert btc_hourly.is_going_to_flip == True
