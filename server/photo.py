# Photo à la demande (P7.6) : commande {"action":"photo"} publiée sur cypherhome/command (QoS 0, non retenue) ;
# photo reçue par POST /upload?kind=manual, jamais écrite en base : seule la dernière est gardée en mémoire,
# effacée à l'activation de la surveillance. Aucun événement.
import json
import threading
import time
from datetime import datetime, timezone
from db.database import db_get_config
from events import events_board_status

COMMAND_TOPIC = "cypherhome/command"
REQUEST_INTERVAL_SECONDS = 10
UPLOAD_WINDOW_SECONDS = 20

# Dernière photo reçue (jpeg, received_at) ou None ; heure (time.monotonic) de la dernière demande acceptée ;
# pending : une photo est attendue (une seule par demande).
latest = None
requested_at = None
pending = False
photo_lock = threading.Lock()


# Demande du dashboard : "active" (surveillance active), "offline" (carte hors ligne), "too_soon" (moins de 10 s
# depuis la demande acceptée précédente), sinon commande publiée et "ok".
def photo_request(client, db):
    global requested_at, pending
    if db_get_config(db)["surveillance_enabled"]:
        return "active"
    if events_board_status() != "online":
        return "offline"
    with photo_lock:
        now = time.monotonic()
        if requested_at is not None and now - requested_at < REQUEST_INTERVAL_SECONDS:
            return "too_soon"
        requested_at, pending = now, True
    client.publish(COMMAND_TOPIC, json.dumps({"action": "photo"}), qos=0, retain=False)
    return "ok"


# Photo reçue de la carte : gardée seulement si elle est attendue et arrive dans les 20 s qui suivent la demande
# (/upload est ouvert à tout le réseau jusqu'en P10). True si gardée.
def photo_store(jpeg):
    global latest, pending
    with photo_lock:
        if not pending or time.monotonic() - requested_at > UPLOAD_WINDOW_SECONDS:
            return False
        latest, pending = (jpeg, datetime.now(timezone.utc)), False
        return True


def photo_latest():
    return latest


# Activation de la surveillance : photo et demande en cours oubliées.
def photo_clear():
    global latest, pending
    with photo_lock:
        latest, pending = None, False
