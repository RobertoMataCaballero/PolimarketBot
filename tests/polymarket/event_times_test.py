from source.interactor.analysis.event_times import get_event_times_from_string


def test_from_string():
    title = "Bitcoin Up or Down - July 26, 6PM ET"
    times = get_event_times_from_string(title)
    assert times is not None
    start = int(times.start.timestamp())
    end = int(times.end.timestamp())
    assert start == 1753567200 # 2025-07-26 18:00:00
    assert end == 1753570860  # 2025-07-26 19:21:00
