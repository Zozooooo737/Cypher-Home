# Validation des réglages du dashboard (config.py, ni base ni broker) : cas valides, puis un cas refusé par règle.
# Consigne reçue de la carte (P6.6) : base, événements et republication remplacés par un état en mémoire.
import copy
import json
import pytest
import config
import surveillance
from config import SCREEN_FIELDS, config_mq2_valid, config_param_valid, config_screen_valid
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


SCREEN = {field: DEFAULT_CONFIG[field] for field in SCREEN_FIELDS}


# Valeurs initiales ; délai maximal, luminosité baissée, mode environnement actif.
def test_screen_valid():
    assert config_screen_valid(SCREEN)
    assert config_screen_valid({"screen_sleep_s": 600, "screen_sleep_mode": "dim", "eco_mode": True})


# Dans l'ordre : délai hors liste, booléen, texte et flottant au lieu du délai, mode inconnu, 1 au lieu d'un
# booléen, champ inconnu.
@pytest.mark.parametrize("change", [
    {"screen_sleep_s": 15},
    {"screen_sleep_s": False},
    {"screen_sleep_s": "30"},
    {"screen_sleep_s": 30.0},
    {"screen_sleep_mode": "dark"},
    {"eco_mode": 1},
    {"unknown": 1},
])
def test_screen_rejected(change):
    assert not config_screen_valid({**SCREEN, **change})


def test_screen_missing_field():
    assert not config_screen_valid({"screen_sleep_s": 0, "screen_sleep_mode": "off"})

@pytest.fixture
def base(monkeypatch):
    state = {"config": copy.deepcopy(DEFAULT_CONFIG), "writes": [], "events": [], "published": []}
    monkeypatch.setattr(config, "db_get_config", lambda db: state["config"])
    monkeypatch.setattr(surveillance, "db_get_config", lambda db: state["config"])
    monkeypatch.setattr(config, "db_set_config", lambda db, fields: state["writes"].append(fields))
    monkeypatch.setattr(config, "events_write", lambda db, event: state["events"].append(event))
    monkeypatch.setattr(config, "mqtt_publish_config", lambda client, db: state["published"].append(True))
    return state


def setpoint_input(param, value):
    return json.dumps({"action": "setpoint", "param": param, "field": "setpoint", "value": value}).encode()


# Consigne seule modifiée, config_changed avec source board, config republiée.
def test_board_setpoint_saved(base):
    surveillance.surveillance_on_input(None, None, setpoint_input("temperature", 21.5))
    assert base["writes"] == [{"params.temperature.setpoint": 21.5}]
    assert [(e["type"], e["source"], e["param"], e["details"]) for e in base["events"]] == [
        ("config_changed", "board", "temperature", {"field": "setpoint", "old": 20, "new": 21.5})]
    assert base["published"] == [True]


# Refus (consigne + tolérance au-delà du critique haut, paramètre sans consigne) : une ligne en console, rien d'écrit.
@pytest.mark.parametrize("param, value", [("temperature", 34.5), ("pressure", 1013)])
def test_board_setpoint_refused(base, capsys, param, value):
    surveillance.surveillance_on_input(None, None, setpoint_input(param, value))
    assert capsys.readouterr().out.startswith("[input] consigne refusee")
    assert base["writes"] == [] and base["events"] == [] and base["published"] == []


# Consigne inchangée : rien d'écrit ni de republié.
def test_board_setpoint_unchanged(base):
    surveillance.surveillance_on_input(None, None, setpoint_input("humidity", 50))
    assert base["writes"] == [] and base["events"] == [] and base["published"] == []


# Courriels (P7.5) : seul le champ modifié est écrit sous notify_email, un config_changed, config republiée.
def test_notify_saved(base):
    values = {"intrusion": True, "smoke_gas": True, "critical": False}
    assert config.config_save(None, None, "notify_email", values, "dashboard")
    assert base["writes"] == [{"notify_email.smoke_gas": True}]
    assert [(e["source"], e["param"], e["details"]) for e in base["events"]] == [
        ("dashboard", "notify_email", {"field": "smoke_gas", "old": False, "new": True})]
    assert base["published"] == [True]


# Dans l'ordre : 1 au lieu d'un booléen, type manquant, type inconnu.
@pytest.mark.parametrize("values", [
    {"intrusion": 1, "smoke_gas": False, "critical": False},
    {"intrusion": True, "smoke_gas": False},
    {"intrusion": True, "smoke_gas": False, "critical": False, "other": True},
])
def test_notify_rejected(base, values):
    assert not config.config_save(None, None, "notify_email", values, "dashboard")
    assert base["writes"] == [] and base["events"] == []
