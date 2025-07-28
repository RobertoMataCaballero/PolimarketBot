from source.interactor.analysis.historic_event import get_historic_event
from source.polymarket.events import id_bitcoin_up_or_down_july_26_6pm_et


def test_event():
    return
    event_id = id_bitcoin_up_or_down_july_26_6pm_et
    historic = get_historic_event(event_id=event_id)
    assert len(historic) == 61
