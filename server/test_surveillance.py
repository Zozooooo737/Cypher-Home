# Surveillance (surveillance.py) : validation de cypherhome/input, armement, PIN et blocage, délai de 10 s et intrusion ;
# ni base ni broker. La base et l'écriture des événements sont remplacées par un état en mémoire, le client MQTT par un
# enregistreur, l'horloge (time.monotonic) pour tester le blocage sans attendre, la minuterie par une minuterie
# déclenchée à la main.
import json
import pytest
from pydantic import ValidationError
import auth
import events
import mqtt_client
import photo
import surveillance

PIN = "1234"
WRONG_PIN = "4321"
PIN_HASH = auth.auth_hash(PIN)
STATE_ON = ("cypherhome/state", {"surveillance_enabled": True, "phase": "idle"}, 1, True)
STATE_OFF = ("cypherhome/state", {"surveillance_enabled": False, "phase": "idle"}, 1, True)
STATE_DELAY = ("cypherhome/state", {"surveillance_enabled": True, "phase": "delay"}, 1, True)
STATE_INTRUSION = ("cypherhome/state", {"surveillance_enabled": True, "phase": "intrusion"}, 1, True)
PIN_REJECTED = ("cypherhome/pin", {"result": "rejected"}, 0, False)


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
    monkeypatch.setattr(surveillance, "phase", "idle")
    monkeypatch.setattr(surveillance, "delay_timer", None)
    # Courriels testés dans test_mail.py.
    monkeypatch.setattr(surveillance, "mail_on_intrusion", lambda db: None)
    return fake


# Minuteries créées par surveillance_on_presence() : jamais lancées, fire() appelle la fonction comme à la fin du délai.
@pytest.fixture
def timers(monkeypatch):
    created = []

    class FakeTimer:
        def __init__(self, interval, function, args):
            self.interval = interval
            self.function = function
            self.args = args
            self.started = False
            self.cancelled = False
            created.append(self)

        def start(self):
            self.started = True

        def cancel(self):
            self.cancelled = True

        def fire(self):
            self.function(*self.args)

    monkeypatch.setattr(surveillance.threading, "Timer", FakeTimer)
    return created


@pytest.fixture
def clock(monkeypatch):
    now = [1000.0]
    monkeypatch.setattr(surveillance.time, "monotonic", lambda: now[0])
    return now


@pytest.fixture
def client():
    return FakeClient()


@pytest.mark.parametrize("message", [
    {"action": "arm"},
    {"action": "pin", "pin": "1234"},
    {"action": "pin", "pin": "4444"},
    {"action": "setpoint", "param": "temperature", "field": "setpoint", "value": 21.5},
    {"action": "setpoint", "param": "humidity", "field": "setpoint", "value": 50},
])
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
    {"action": "setpoint", "param": "temperature", "field": "tolerance", "value": 2},
    {"action": "setpoint", "param": "mq2", "field": "setpoint", "value": 3000},
    {"action": "setpoint", "param": "temperature", "field": "setpoint", "value": "21"},
    {"action": "setpoint", "param": "temperature", "field": "setpoint", "value": True},
    {"action": "setpoint", "param": "temperature", "field": "setpoint"},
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


# Photo à la demande (P7.6) effacée à l'activation.
def test_arm_clears_manual_photo(base, client, monkeypatch):
    monkeypatch.setattr(photo, "latest", (b"\xff\xd8\xff\xd9", None))
    surveillance.surveillance_arm(client, None, "board")
    assert photo.photo_latest() is None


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


def pin_input(pin):
    return json.dumps({"action": "pin", "pin": pin}).encode()


# Réponses sur cypherhome/pin (D12) : PIN faux de la carte = rejected.
def test_board_wrong_pin_replies_rejected(base, client, clock):
    surveillance.surveillance_arm(client, None, "board")
    surveillance.surveillance_on_input(client, None, pin_input(WRONG_PIN))
    assert client.published == [STATE_ON, PIN_REJECTED]


# 5e échec : locked avec 60 s tout de suite ; pendant le blocage, locked avec les secondes restantes.
def test_board_lock_replies_locked_with_wait(base, client, clock):
    surveillance.surveillance_arm(client, None, "board")
    for _ in range(surveillance.PIN_MAX_FAILURES):
        surveillance.surveillance_on_input(client, None, pin_input(WRONG_PIN))
    assert client.published[-2:] == [PIN_REJECTED, ("cypherhome/pin", {"result": "locked", "wait": 60}, 0, False)]
    clock[0] += 20.5
    surveillance.surveillance_on_input(client, None, pin_input(PIN))
    assert client.published[-1] == ("cypherhome/pin", {"result": "locked", "wait": 40}, 0, False)


# Aucune réponse : PIN juste (l'état change), PIN ignoré hors surveillance, PIN faux saisi dans le dashboard.
def test_no_pin_reply_when_good_ignored_or_dashboard(base, client, clock):
    surveillance.surveillance_on_input(client, None, pin_input(WRONG_PIN))
    surveillance.surveillance_arm(client, None, "board")
    surveillance.surveillance_pin(client, None, WRONG_PIN, "dashboard")
    surveillance.surveillance_on_input(client, None, pin_input(PIN))
    assert client.published == [STATE_ON, STATE_OFF]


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


def test_presence_starts_10_s_delay(base, client, timers):
    surveillance.surveillance_arm(client, None, "board")
    surveillance.surveillance_on_presence(client, None)
    assert surveillance.phase == "delay"
    assert client.published == [STATE_ON, STATE_DELAY]
    assert len(timers) == 1 and timers[0].interval == surveillance.DELAY_SECONDS and timers[0].started


@pytest.mark.parametrize("active", [False, True])
def test_presence_ignored_outside_active_idle(base, client, timers, active):
    if active:
        surveillance.surveillance_arm(client, None, "board")
        surveillance.surveillance_on_presence(client, None)
    published = list(client.published)
    surveillance.surveillance_on_presence(client, None)
    assert client.published == published
    assert len(timers) == (1 if active else 0)


def test_delay_expiry_gives_intrusion(base, client, timers):
    surveillance.surveillance_arm(client, None, "board")
    surveillance.surveillance_on_presence(client, None)
    timers[0].fire()
    assert surveillance.phase == "intrusion"
    assert base.events[-1] == ("intrusion", "server")
    assert client.published[-1] == STATE_INTRUSION


# PIN juste pendant le délai : neutralized seul, minuterie annulée ; une fin de délai tardive ne fait plus rien.
def test_good_pin_in_delay_neutralizes(base, client, timers):
    surveillance.surveillance_arm(client, None, "board")
    surveillance.surveillance_on_presence(client, None)
    assert surveillance.surveillance_pin(client, None, PIN, "board") == "neutralized"
    assert timers[0].cancelled
    assert not base.enabled and surveillance.phase == "idle"
    assert base.events == [("surveillance_on", "board"), ("neutralized", "board")]
    assert client.published[-1] == STATE_OFF
    timers[0].fire()
    assert base.events[-1] == ("neutralized", "board") and client.published[-1] == STATE_OFF


def test_good_pin_in_intrusion_disarms(base, client, timers):
    surveillance.surveillance_arm(client, None, "board")
    surveillance.surveillance_on_presence(client, None)
    timers[0].fire()
    assert surveillance.surveillance_pin(client, None, PIN, "board") == "disarmed"
    assert not base.enabled and surveillance.phase == "idle"
    assert base.events == [("surveillance_on", "board"), ("intrusion", "server"), ("surveillance_off", "board")]
    assert client.published[-1] == STATE_OFF


def test_wrong_pin_in_delay_keeps_delay(base, client, timers):
    surveillance.surveillance_arm(client, None, "board")
    surveillance.surveillance_on_presence(client, None)
    assert surveillance.surveillance_pin(client, None, WRONG_PIN, "board") == "rejected"
    assert surveillance.phase == "delay" and not timers[0].cancelled
    timers[0].fire()
    assert surveillance.phase == "intrusion"


# Blocage pendant le délai : PIN juste refusé, le délai continue jusqu'à l'intrusion.
def test_lock_during_delay_still_intrusion(base, client, clock, timers):
    surveillance.surveillance_arm(client, None, "board")
    for _ in range(surveillance.PIN_MAX_FAILURES):
        surveillance.surveillance_pin(client, None, WRONG_PIN, "board")
    surveillance.surveillance_on_presence(client, None)
    assert surveillance.surveillance_pin(client, None, PIN, "board") == "locked"
    timers[0].fire()
    assert surveillance.phase == "intrusion" and base.enabled


def test_arm_during_delay_ignored(base, client, timers):
    surveillance.surveillance_arm(client, None, "board")
    surveillance.surveillance_on_presence(client, None)
    assert not surveillance.surveillance_arm(client, None, "board")
    assert surveillance.phase == "delay"
    assert base.events == [("surveillance_on", "board")]


class FakeMessage:
    def __init__(self, topic, payload):
        self.topic = topic
        self.payload = payload


# Aiguillage de cypherhome/events : seul un presence_detected valide démarre le délai ; les autres événements
# valides passent par les règles de courriel (P7.5).
@pytest.mark.parametrize("payload, calls_expected", [
    (b'{"at":"2026-11-28T12:00:00Z","type":"presence_detected"}', ["delay"]),
    (b'{"at":"2026-11-28T12:00:00Z","type":"critical","param":"temperature","value":36}', ["mail"]),
    (b'{"at":"2026-11-28T12:00:00","type":"presence_detected"}', []),
])
def test_events_route_presence_to_delay(monkeypatch, client, payload, calls_expected):
    calls = []
    monkeypatch.setattr(events, "db_insert_event", lambda db, event: None)
    monkeypatch.setattr(mqtt_client, "surveillance_on_presence", lambda client, db: calls.append("delay"))
    monkeypatch.setattr(mqtt_client, "mail_on_event", lambda db, event: calls.append("mail"))
    mqtt_client.mqtt_on_message(client, None, FakeMessage("cypherhome/events", payload))
    assert calls == calls_expected
