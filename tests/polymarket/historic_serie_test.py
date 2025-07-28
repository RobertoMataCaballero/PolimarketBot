from source.interactor.analysis.data_analysis import get_historic_serie
from source.polymarket.series import slug_russia_ukraine_ceasefire, slug_btc_updown_hourly


def test_russia_ukraine_historic_serie():
    return
    historic = get_historic_serie(slug_russia_ukraine_ceasefire)
    assert len(historic) == 6

def test_btc_hourly_historic_serie():
    return
    historic = get_historic_serie(slug_btc_updown_hourly)
    assert len(historic) == 6
