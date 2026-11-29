# Validation des réglages du dashboard (config.py, ni base ni broker) : cas valides, puis un cas refusé par règle.
import pytest
from config import config_mq2_valid, config_param_valid
from db.database import DEFAULT_CONFIG

TEMPERATURE = DEFAULT_CONFIG["params"]["temperature"]
REMOVED = {"setpoint": None, "tolerance": None, "critical_low": None, "critical_high": None}


# Température 20 ± 1 (critique 5 et 35) ; gaz sans critique haut, consigne + tolérance au-delà de 100 ; consigne retirée.
def test_param_valid():
    assert config_param_valid("temperature", TEMPERATURE)
    assert config_param_valid("gas", DEFAULT_CONFIG["params"]["gas"])
    assert config_param_valid("pressure", REMOVED)


# Dans l'ordre : hors de la plage de P5.2, tolérance nulle, critique bas ≥ consigne − tolérance, critique haut
# ≤ consigne + tolérance, consigne retirée sans les autres champs, texte au lieu d'un nombre, champ inconnu.
@pytest.mark.parametrize("change", [
    {"critical_high": 90},
    {"tolerance": 0},
    {"critical_low": 19.5},
    {"critical_high": 20.5},
    {"setpoint": None},
    {"setpoint": "20"},
    {"unknown": 1},
])
def test_param_rejected(change):
    assert not config_param_valid("temperature", {**TEMPERATURE, **change})


def test_mq2_valid():
    assert config_mq2_valid({"mq2_alert": 3000, "mq2_release": 2500})


# Dans l'ordre : fin d'alerte égale au seuil, seuil au-delà de 16 383, nombre non entier.
@pytest.mark.parametrize("values", [
    {"mq2_alert": 3000, "mq2_release": 3000},
    {"mq2_alert": 16384, "mq2_release": 2500},
    {"mq2_alert": 3000.0, "mq2_release": 2500},
])
def test_mq2_rejected(values):
    assert not config_mq2_valid(values)
