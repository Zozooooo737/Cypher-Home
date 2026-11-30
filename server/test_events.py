# Validation des messages cypherhome/events (modèle Event seul : ni base ni broker).
import json
import pytest
from pydantic import ValidationError
from events import Event

VALID = {
    "at": "2026-11-27T10:00:00Z",
    "type": "out_of_tolerance",
    "param": "temperature",
    "value": 22.4,
    "details": "consigne 20 +/- 1",
}


def validate(message):
    return Event.model_validate_json(json.dumps(message))


def test_valid():
    validate(VALID)


# Messages fumée publiés par la carte (P6.2) : valeur brute entière, seuil dans details.
@pytest.mark.parametrize("message", [
    {"at": "2026-11-30T10:00:00Z", "type": "smoke_gas", "param": "mq2", "value": 3412, "details": "seuil 3000"},
    {"at": "2026-11-30T10:01:00Z", "type": "smoke_gas_end", "param": "mq2", "value": 2310},
])
def test_smoke_valid(message):
    validate(message)


def test_optional_fields_absent():
    validate({"at": "2026-11-27T10:00:00+00:00", "type": "presence_detected"})


@pytest.mark.parametrize("field", ["at", "type"])
def test_missing_field_rejected(field):
    with pytest.raises(ValidationError):
        validate({k: v for k, v in VALID.items() if k != field})


@pytest.mark.parametrize("change", [
    {"type": "unknown"},
    {"type": "intrusion"},
    {"type": "connection_lost"},
    {"at": "2026-11-27T10:00:00"},
    {"at": "2026-11-27T11:00:00+01:00"},
    {"param": "co2"},
    {"value": "22.4"},
    {"details": "x" * 201},
    {"source": "server"},
])
def test_invalid_value_rejected(change):
    with pytest.raises(ValidationError):
        validate({**VALID, **change})


def test_not_json_rejected():
    with pytest.raises(ValidationError):
        Event.model_validate_json(b"pas du json")
