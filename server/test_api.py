# Validation des paramètres des routes /api (modèles MeasuresQuery et EventsQuery seuls : ni base ni HTTP).
from datetime import timedelta
import pytest
from pydantic import ValidationError
from api import EventsQuery, MeasuresQuery

SINCE = "2026-11-27T00:00:00Z"


def test_measures_period_valid():
    query = MeasuresQuery(since=SINCE, until="2026-12-04T00:00:00Z")
    assert query.until - query.since == timedelta(days=7)


def test_measures_until_defaults_to_now():
    assert MeasuresQuery(since="2026-11-26T00:00:00Z").until.utcoffset() == timedelta(0)


@pytest.mark.parametrize("params", [
    {},
    {"since": "2026-11-27T00:00:00"},
    {"since": SINCE, "until": SINCE},
    {"since": SINCE, "until": "2026-11-26T00:00:00Z"},
    {"since": SINCE, "until": "2026-12-04T00:00:01Z"},
    {"since": SINCE, "until": "2026-11-28T00:00:00Z", "limit": "10"},
])
def test_measures_rejected(params):
    with pytest.raises(ValidationError):
        MeasuresQuery(**params)


def test_events_defaults():
    query = EventsQuery()
    assert query.type is None and query.limit == 50


def test_events_valid():
    query = EventsQuery(type="intrusion", limit="200")
    assert query.type == "intrusion" and query.limit == 200


@pytest.mark.parametrize("params", [
    {"limit": "0"},
    {"limit": "201"},
    {"limit": "abc"},
    {"type": "unknown"},
    {"since": SINCE},
])
def test_events_rejected(params):
    with pytest.raises(ValidationError):
        EventsQuery(**params)
