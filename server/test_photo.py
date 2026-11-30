# Photo à la demande (photo.py) : règles de refus de la demande, fenêtre de 20 s pour /upload?kind=manual, effacement
# à l'activation ; ni base ni broker. Config et statut de la carte remplacés, client MQTT par un enregistreur, horloge
# (time.monotonic) avancée à la main.
import json
import pytest
import photo

JPEG = b"\xff\xd8\x01\xff\xd9"
COMMAND = ("cypherhome/command", {"action": "photo"}, 0, False)


class FakeClient:
    def __init__(self):
        self.published = []

    def publish(self, topic, payload, qos, retain):
        self.published.append((topic, json.loads(payload), qos, retain))


# Surveillance inactive, carte en ligne, horloge à 1000 s ; aucune demande ni photo.
@pytest.fixture
def board(monkeypatch):
    state = {"enabled": False, "status": "online", "now": 1000.0}
    monkeypatch.setattr(photo, "db_get_config", lambda db: {"surveillance_enabled": state["enabled"]})
    monkeypatch.setattr(photo, "events_board_status", lambda: state["status"])
    monkeypatch.setattr(photo.time, "monotonic", lambda: state["now"])
    monkeypatch.setattr(photo, "latest", None)
    monkeypatch.setattr(photo, "requested_at", None)
    monkeypatch.setattr(photo, "pending", False)
    return state


def test_request_published(board):
    client = FakeClient()
    assert photo.photo_request(client, None) == "ok"
    assert client.published == [COMMAND]


@pytest.mark.parametrize("change, result", [({"enabled": True}, "active"), ({"status": "offline"}, "offline"),
                                            ({"status": None}, "offline")])
def test_request_refused(board, change, result):
    board.update(change)
    client = FakeClient()
    assert photo.photo_request(client, None) == result
    assert client.published == []


def test_request_too_soon(board):
    client = FakeClient()
    photo.photo_request(client, None)
    board["now"] += 9.9
    assert photo.photo_request(client, None) == "too_soon"
    board["now"] += 0.1
    assert photo.photo_request(client, None) == "ok"
    assert client.published == [COMMAND, COMMAND]


def test_store_after_request(board):
    photo.photo_request(FakeClient(), None)
    board["now"] += 20
    assert photo.photo_store(JPEG)
    assert photo.photo_latest()[0] == JPEG


# Photo non demandée, arrivée après 20 s, ou deuxième photo pour une même demande : refusée.
def test_store_without_request(board):
    assert not photo.photo_store(JPEG)
    assert photo.photo_latest() is None


def test_store_too_late(board):
    photo.photo_request(FakeClient(), None)
    board["now"] += 20.1
    assert not photo.photo_store(JPEG)


def test_store_once_per_request(board):
    photo.photo_request(FakeClient(), None)
    assert photo.photo_store(JPEG)
    assert not photo.photo_store(b"\xff\xd8\x02\xff\xd9")
    assert photo.photo_latest()[0] == JPEG


# Activation de la surveillance : photo effacée et demande en cours oubliée.
def test_clear(board):
    photo.photo_request(FakeClient(), None)
    photo.photo_store(JPEG)
    board["now"] += 10
    photo.photo_request(FakeClient(), None)
    photo.photo_clear()
    assert photo.photo_latest() is None
    assert not photo.photo_store(JPEG)
