# Règles d'envoi des courriels (mail.py, P7.5) : envoi SMTP, base et minuterie remplacés par un état en mémoire ;
# la minuterie de 20 s est déclenchée à la main. Construction du message testée sans envoi.
from datetime import datetime, timezone
import pytest
from bson import ObjectId
import mail
import upload

JPEG = b"\xff\xd8photo\xff\xd9"
IMAGE_ID = ObjectId()
TO = "proprietaire@example.com"
AT = datetime(2026, 11, 30, 13, 5, 0, tzinfo=timezone.utc)
TIMERS = []


class FakeTimer:
    def __init__(self, interval, function, args):
        self.function, self.args, self.cancelled = function, args, False
        TIMERS.append(self)

    def start(self):
        pass

    def cancel(self):
        self.cancelled = True

    def fire(self):
        self.function(*self.args)


@pytest.fixture
def state(monkeypatch):
    TIMERS.clear()
    st = {"notify": {"intrusion": True, "smoke_gas": False, "critical": False}, "presence": [], "sent": [],
          "account": {"username": "admin", "email": TO}}
    monkeypatch.setattr(mail, "db_get_config", lambda db: {"notify_email": st["notify"]})
    monkeypatch.setattr(mail, "db_get_account", lambda db: st["account"])
    monkeypatch.setattr(mail, "db_events", lambda db, types, limit: st["presence"])
    monkeypatch.setattr(mail, "db_image", lambda db, image_id: JPEG if image_id == IMAGE_ID else None)
    monkeypatch.setattr(mail, "mail_send", lambda to, title, rows, jpeg=None: st["sent"].append((title, rows, jpeg)) if to == TO else None)
    monkeypatch.setattr(mail.threading, "Timer", FakeTimer)
    monkeypatch.setattr(mail, "intrusion_timer", None)
    return st


# Photo déjà rattachée au presence_detected : courriel aussitôt, photo jointe sans ligne qui l'annonce, aucune attente.
def test_intrusion_with_photo(state):
    state["presence"] = [{"type": "presence_detected", "image_id": str(IMAGE_ID)}]
    mail.mail_on_intrusion(None)
    (title, rows, jpeg), = state["sent"]
    assert title == "Intrusion détectée" and jpeg == JPEG and [label for label, _ in rows] == ["Heure (Paris)"]
    assert TIMERS == []


# Photo rattachée après l'intrusion : un seul courriel, avec la photo ; la fin des 20 s n'envoie rien de plus.
def test_intrusion_photo_later(state):
    state["presence"] = [{"type": "presence_detected", "image_id": None}]
    mail.mail_on_intrusion(None)
    assert state["sent"] == []
    mail.mail_intrusion_flush(JPEG)
    TIMERS[0].fire()
    assert [j for _, _, j in state["sent"]] == [JPEG] and TIMERS[0].cancelled


# Pas de photo en 20 s : courriel sans photo, « image indisponible ».
def test_intrusion_without_photo(state):
    mail.mail_on_intrusion(None)
    TIMERS[0].fire()
    (_, rows, jpeg), = state["sent"]
    assert jpeg is None and ("Photo de détection", "indisponible") in rows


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
    assert state["sent"] == [] and TIMERS == []


# Aucun compte, ou compte sans courriel : aucun courriel ni attente.
@pytest.mark.parametrize("account", [None, {"username": "admin"}])
def test_no_recipient(state, account):
    state["account"] = account
    mail.mail_on_intrusion(None)
    assert state["sent"] == [] and TIMERS == []


# Seuil critique coché : paramètre, valeur avec unité, sens et heure de Paris (UTC+1 en novembre), sans image.
def test_critical_sent(state):
    state["notify"]["critical"] = True
    mail.mail_on_event(None, {"type": "critical", "at": AT, "param": "temperature", "value": 36.2, "details": "high"})
    assert state["sent"] == [("Seuil critique dépassé", [
        ("Paramètre", "Température"), ("Valeur", "36.2 °C"), ("Sens", "au-dessus du seuil critique haut"),
        ("Heure (Paris)", "30/11/2026 à 14:05:00")], None)]


def test_smoke_sent(state):
    state["notify"]["smoke_gas"] = True
    mail.mail_on_event(None, {"type": "smoke_gas", "at": AT, "param": "mq2", "value": 3200})
    assert state["sent"] == [("Fumée ou gaz détecté", [
        ("Paramètre", "Fumée / gaz (MQ-2)"), ("Valeur", "3200"), ("Heure (Paris)", "30/11/2026 à 14:05:00")], None)]


# Types décochés (valeurs initiales) et événement d'un autre type : aucun courriel.
@pytest.mark.parametrize("event_type", ["smoke_gas", "critical", "out_of_tolerance"])
def test_event_not_sent(state, event_type):
    mail.mail_on_event(None, {"type": event_type, "at": AT, "param": "temperature", "value": 30})
    assert state["sent"] == []


# Message : objet, version texte, version HTML (valeurs échappées), logo et photo liés au HTML, photo sous detection.jpg.
def test_message_built():
    message = mail.mail_message("Intrusion détectée", [("Heure", "<14:05>")], JPEG)
    assert message["Subject"] == "Cypher Home : Intrusion détectée"
    text = message.get_body(("plain",)).get_content()
    assert "Heure : <14:05>" in text
    page = message.get_body(("html",))
    assert "&lt;14:05&gt;" in page.get_content() and 'src="cid:detection"' in page.get_content()
    assert [part["Content-ID"] for part in message.walk() if part.get_content_maintype() == "image"] == [
        "<logo>", "<detection>"]
    image, = [part for part in message.walk() if part.get_content_type() == "image/jpeg"]
    assert image.get_content() == JPEG and image.get_filename() == "detection.jpg"
