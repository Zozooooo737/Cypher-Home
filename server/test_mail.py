# Règles d'envoi des courriels (mail.py, P7.5) : envoi SMTP, base et minuterie remplacés par un état en mémoire ;
# la minuterie de 20 s est déclenchée à la main.
from datetime import datetime, timezone
import pytest
from bson import ObjectId
import mail
import upload

JPEG = b"\xff\xd8photo\xff\xd9"
IMAGE_ID = ObjectId()
AT = datetime(2026, 11, 30, 13, 5, 0, tzinfo=timezone.utc)


class FakeTimer:
    def __init__(self, interval, function, args):
        self.function, self.args, self.cancelled = function, args, False
        timers.append(self)

    def start(self):
        pass

    def cancel(self):
        self.cancelled = True

    def fire(self):
        self.function(*self.args)


timers = []


@pytest.fixture
def state(monkeypatch):
    timers.clear()
    st = {"notify": {"intrusion": True, "smoke_gas": False, "critical": False}, "presence": [], "sent": []}
    monkeypatch.setattr(mail, "db_get_config", lambda db: {"notify_email": st["notify"]})
    monkeypatch.setattr(mail, "db_events", lambda db, types, limit: st["presence"])
    monkeypatch.setattr(mail, "db_image", lambda db, image_id: JPEG if image_id == IMAGE_ID else None)
    monkeypatch.setattr(mail, "mail_send", lambda subject, text, jpeg=None: st["sent"].append((subject, text, jpeg)))
    monkeypatch.setattr(mail.threading, "Timer", FakeTimer)
    monkeypatch.setattr(mail, "intrusion_timer", None)
    return st


# Photo déjà rattachée au presence_detected : courriel aussitôt, JPEG en pièce jointe, aucune attente.
def test_intrusion_with_photo(state):
    state["presence"] = [{"type": "presence_detected", "image_id": str(IMAGE_ID)}]
    mail.mail_on_intrusion(None)
    assert [(s, j) for s, _, j in state["sent"]] == [("Cypher Home : intrusion", JPEG)]
    assert timers == []


# Photo rattachée après l'intrusion : un seul courriel, avec la photo ; la fin des 20 s n'envoie rien de plus.
def test_intrusion_photo_later(state):
    state["presence"] = [{"type": "presence_detected", "image_id": None}]
    mail.mail_on_intrusion(None)
    assert state["sent"] == []
    mail.mail_intrusion_flush(JPEG)
    timers[0].fire()
    assert [j for _, _, j in state["sent"]] == [JPEG] and timers[0].cancelled


# Pas de photo en 20 s : courriel sans pièce jointe, « Image indisponible ».
def test_intrusion_without_photo(state):
    mail.mail_on_intrusion(None)
    timers[0].fire()
    (_, text, jpeg), = state["sent"]
    assert jpeg is None and "Image indisponible." in text


# Photo de détection sans intrusion en attente (cas normal : photo reçue pendant le délai) : aucun courriel.
def test_photo_without_pending_intrusion(state):
    mail.mail_intrusion_flush(JPEG)
    assert state["sent"] == []


# upload.py : photo de détection rattachée = courriel en attente envoyé ; photo d'activation : rien.
@pytest.mark.parametrize("kind, sent", [("detection", 1), ("arming", 0)])
def test_upload_flushes_detection(state, monkeypatch, kind, sent):
    monkeypatch.setattr(upload, "db_insert_image", lambda db, image: IMAGE_ID)
    monkeypatch.setattr(upload, "db_attach_image", lambda db, event_type, since, image_id: {"type": event_type})
    mail.mail_on_intrusion(None)
    upload.upload_store(None, kind, JPEG)
    assert len(state["sent"]) == sent


# Type décoché : aucun courriel ni attente.
def test_intrusion_disabled(state):
    state["notify"]["intrusion"] = False
    mail.mail_on_intrusion(None)
    assert state["sent"] == [] and timers == []


# Seuil critique coché : paramètre, valeur, sens et heure de Paris (UTC+1 en novembre), sans image.
def test_critical_sent(state):
    state["notify"]["critical"] = True
    mail.mail_on_event(None, {"type": "critical", "at": AT, "param": "temperature", "value": 36.2, "details": "high"})
    (subject, text, jpeg), = state["sent"]
    assert subject == "Cypher Home : Seuil critique dépassé" and jpeg is None
    assert text == ("Paramètre : Température\nValeur : 36.2\nSens : au-dessus du seuil\n"
                    "Heure (Paris) : 30/11/2026 14:05:00")


def test_smoke_sent(state):
    state["notify"]["smoke_gas"] = True
    mail.mail_on_event(None, {"type": "smoke_gas", "at": AT, "param": "mq2", "value": 3200})
    assert state["sent"][0][1] == "Paramètre : Fumée / gaz (MQ-2)\nValeur : 3200\nHeure (Paris) : 30/11/2026 14:05:00"


# Types décochés (valeurs initiales) et événement d'un autre type : aucun courriel.
@pytest.mark.parametrize("event_type", ["smoke_gas", "critical", "out_of_tolerance"])
def test_event_not_sent(state, event_type):
    mail.mail_on_event(None, {"type": event_type, "at": AT, "param": "temperature", "value": 30})
    assert state["sent"] == []
