# Surveillance (surveillance.py) : validation de cypherhome/input, armement, PIN et blocage ; ni base ni broker.
# La base et l'écriture des événements sont remplacées par un état en mémoire, le client MQTT par un enregistreur,
# l'horloge (time.monotonic) pour tester le blocage sans attendre.
import json
import pytest
from pydantic import ValidationError
import auth
import surveillance

PIN = "1234"
WRONG_PIN = "4321"
PIN_HASH = auth.auth_hash(PIN)
STATE_ON = ("cypherhome/state", {"surveillance_enabled": True, "phase": "idle"}, 1, True)
STATE_OFF = ("cypherhome/state", {"surveillance_enabled": False, "phase": "idle"}, 1, True)


class FakeClient:
    def __init__(self):
        self.published = []

    def publish(self, topic, payload, qos, retain):
        self.published.append((topic, json.loads(payload), qos, retain))


class FakeBase:
    def __init__(self):
        self.enabled = False
        self.events = []

    def set_surveillance(self, db, enabled):
        changed = self.enabled != enabled
        self.enabled = enabled
        return changed


@pytest.fixture
def base(monkeypatch):
    fake = FakeBase()
    monkeypatch.setattr(surveillance, "db_get_config", lambda db: {"surveillance_enabled": fake.enabled})
    monkeypatch.setattr(surveillance, "db_set_surveillance", fake.set_surveillance)
    monkeypatch.setattr(surveillance, "db_get_account", lambda db: {"pin_hash": PIN_HASH})
    monkeypatch.setattr(surveillance, "events_write", lambda db, event: fake.events.append((event["type"], event["source"])))
    monkeypatch.setattr(surveillance, "pin_failures", 0)
    monkeypatch.setattr(surveillance, "pin_locked_until", 0.0)
    return fake


@pytest.fixture
def clock(monkeypatch):
    now = [1000.0]
    monkeypatch.setattr(surveillance.time, "monotonic", lambda: now[0])
    return now


@pytest.fixture
def client():
    return FakeClient()


@pytest.mark.parametrize("message", [{"action": "arm"}, {"action": "pin", "pin": "1234"}, {"action": "pin", "pin": "4444"}])
def test_valid_input(message):
    surveillance.Input.validate_json(json.dumps(message))


@pytest.mark.parametrize("message", [
    {"action": "disarm"},
    {"action": "arm", "pin": "1234"},
    {"action": "pin"},
    {"action": "pin", "pin": "1235"},
    {"action": "pin", "pin": "123"},
    {"action": "pin", "pin": "12345"},
    {"action": "pin", "pin": 1234},
    {"action": "setpoint", "param": "temperature", "field": "setpoint", "value": 21},
])
def test_invalid_input_rejected(message):
    with pytest.raises(ValidationError):
        surveillance.Input.validate_json(json.dumps(message))


def test_not_json_rejected():
    with pytest.raises(ValidationError):
        surveillance.Input.validate_json("pas du json")


def test_arm_publishes_retained_state_and_event(base, client):
    assert surveillance.surveillance_arm(client, None, "board")
    assert base.enabled
    assert base.events == [("surveillance_on", "board")]
    assert client.published == [STATE_ON]


def test_arm_when_active_ignored(base, client):
    surveillance.surveillance_arm(client, None, "board")
    assert not surveillance.surveillance_arm(client, None, "board")
    assert base.events == [("surveillance_on", "board")]
    assert client.published == [STATE_ON]


@pytest.mark.parametrize("pin", [PIN, WRONG_PIN])
def test_pin_ignored_when_inactive(base, client, pin):
    assert surveillance.surveillance_pin(client, None, pin, "board") == "ignored"
    assert base.events == [] and client.published == []
    assert surveillance.pin_failures == 0


def test_good_pin_disarms(base, client):
    surveillance.surveillance_arm(client, None, "board")
    assert surveillance.surveillance_pin(client, None, PIN, "board") == "disarmed"
    assert not base.enabled
    assert base.events == [("surveillance_on", "board"), ("surveillance_off", "board")]
    assert client.published == [STATE_ON, STATE_OFF]


def test_wrong_pin_rejected(base, client):
    surveillance.surveillance_arm(client, None, "board")
    assert surveillance.surveillance_pin(client, None, WRONG_PIN, "board") == "rejected"
    assert base.enabled
    assert base.events[-1] == ("pin_rejected", "board")
    assert client.published == [STATE_ON]


# 5e échec consécutif : PIN bloqué 60 s, même juste (sans vérification ni événement) ; accepté ensuite.
def test_lock_after_5_failures(base, client, clock):
    surveillance.surveillance_arm(client, None, "board")
    for _ in range(surveillance.PIN_MAX_FAILURES):
        assert surveillance.surveillance_pin(client, None, WRONG_PIN, "board") == "rejected"
    assert surveillance.surveillance_pin(client, None, PIN, "board") == "locked"
    clock[0] += surveillance.PIN_LOCK_SECONDS - 1
    assert surveillance.surveillance_pin(client, None, PIN, "board") == "locked"
    assert base.enabled
    assert base.events.count(("pin_rejected", "board")) == surveillance.PIN_MAX_FAILURES
    clock[0] += 1
    assert surveillance.surveillance_pin(client, None, PIN, "board") == "disarmed"


# Un PIN juste remet le compteur à zéro : 4 échecs, PIN juste, puis 1 échec ne bloque pas.
def test_good_pin_resets_failures(base, client, clock):
    surveillance.surveillance_arm(client, None, "board")
    for _ in range(surveillance.PIN_MAX_FAILURES - 1):
        surveillance.surveillance_pin(client, None, WRONG_PIN, "board")
    assert surveillance.surveillance_pin(client, None, PIN, "board") == "disarmed"
    surveillance.surveillance_arm(client, None, "board")
    assert surveillance.surveillance_pin(client, None, WRONG_PIN, "board") == "rejected"
    assert surveillance.surveillance_pin(client, None, PIN, "board") == "disarmed"


def test_input_routes_arm_and_pin(base, client):
    surveillance.surveillance_on_input(client, None, b'{"action":"arm"}')
    assert base.enabled
    surveillance.surveillance_on_input(client, None, b'{"action":"pin","pin":"1234"}')
    assert not base.enabled


# Rejet : une ligne en console, sans la valeur du PIN, et rien de fait.
def test_rejected_input_logged_without_pin(base, client, capsys):
    surveillance.surveillance_on_input(client, None, b'{"action":"pin","pin":"9999"}')
    output = capsys.readouterr().out
    assert output.startswith("[input] rejete")
    assert "9999" not in output
    assert base.events == [] and client.published == []


def test_on_connect_publishes_state_from_base(base, client):
    base.enabled = True
    surveillance.surveillance_on_connect(client, None)
    assert client.published == [STATE_ON]
