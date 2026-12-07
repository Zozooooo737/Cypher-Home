# Validation des messages cypherhome/measures (modèle Measure seul : ni base ni broker).
import json
import pytest
from pydantic import ValidationError
from measures import Measure

VALID = {
    "measured_at": "2026-11-27T10:00:00Z",
    "temperature_c": 21.5,
    "humidity_pct": 48.2,
    "pressure_hpa": 1009.4,
    "gas_ohm": 29400.0,
    "air_quality_pct": 87,
    "mq2_raw": 1200,
    "battery_pct": 63,
    "battery_v": 3.88,
    "battery_rate_pct_h": -1.2,
    "states": {"temperature": "ok", "humidity": "out"},
}


def validate(message):
    return Measure.model_validate_json(json.dumps(message))


def test_valid():
    validate(VALID)


# Préchauffage du MQ-2 : mq2_raw absent ; sans batterie : battery_pct absent ; air_quality_pct (carte non reflashée) et states facultatifs.
def test_optional_fields_absent():
    validate({k: v for k, v in VALID.items() if k not in ("mq2_raw", "battery_pct", "battery_v", "battery_rate_pct_h", "air_quality_pct", "states")})


@pytest.mark.parametrize("field", ["measured_at", "temperature_c", "humidity_pct", "pressure_hpa", "gas_ohm"])
def test_missing_field_rejected(field):
    with pytest.raises(ValidationError):
        validate({k: v for k, v in VALID.items() if k != field})


@pytest.mark.parametrize("change", [
    {"temperature_c": 150},
    {"humidity_pct": -1},
    {"pressure_hpa": 200},
    {"gas_ohm": 0},
    {"air_quality_pct": 101},
    {"air_quality_pct": 50.5},
    {"mq2_raw": 16384},
    {"mq2_raw": 12.5},
    {"battery_pct": 101},
    {"battery_pct": 63.1},
    {"battery_v": 5.2},
    {"battery_rate_pct_h": 7000},
    {"temperature_c": "21.5"},
    {"measured_at": "2026-11-27T10:00:00"},
    {"measured_at": "2026-11-27T11:00:00+01:00"},
    {"states": {"temperature": "bad"}},
    {"states": {"co2": "ok"}},
    {"unknown": 1},
])
def test_invalid_value_rejected(change):
    with pytest.raises(ValidationError):
        validate({**VALID, **change})


def test_not_json_rejected():
    with pytest.raises(ValidationError):
        Measure.model_validate_json(b"pas du json")
