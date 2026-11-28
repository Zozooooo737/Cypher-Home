# Événements : reçus de la carte sur cypherhome/events, ou créés par le serveur quand cypherhome/status change.
# Écrits aussitôt ; base injoignable = événement perdu, une ligne en console (DECISIONS.md, « Serveur (P5.2) »).
from datetime import datetime, timezone
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field, ValidationError
from pymongo.errors import PyMongoError
from db.database import db_insert_event, db_last_connection_event
from measures import UtcDatetime

# Type d'événement créé selon le nouveau statut de la carte.
CONNECTION_EVENTS = {"offline": "connection_lost", "online": "connection_restored"}


# Format du message : seuls les types produits par la carte ; les autres types de D7 sont créés par le serveur.
class Event(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, allow_inf_nan=False)
    at: UtcDatetime
    type: Literal["out_of_tolerance", "back_in_tolerance", "critical", "smoke_gas", "smoke_gas_end", "presence_detected"]
    param: Literal["temperature", "humidity", "pressure", "gas", "mq2"] | None = None
    value: float | None = None
    details: str | None = Field(default=None, max_length=200)


# Dernier statut connu de la carte ("online", "offline"), None tant qu'aucun n'a été reçu depuis le démarrage.
board_status = None


# Lecture pour le dashboard : "online", "offline" ou None.
def events_board_status():
    return board_status


def events_write(db, event):
    try:
        db_insert_event(db, event)
    except PyMongoError as error:
        print(f"[events] base injoignable, evenement perdu ({event['type']}) : {type(error).__name__}")


# Événement de la carte : validé, complété par le serveur, puis écrit ; renvoyé, ou None si rejeté (une ligne en console).
def events_on_message(db, payload):
    try:
        event = Event.model_validate_json(payload)
    except ValidationError as error:
        first = error.errors()[0]
        print(f"[events] rejete : {'.'.join(map(str, first['loc']))} {first['msg']}")
        return None
    record = {**event.model_dump(exclude_none=True), "source": "board", "image_id": None}
    events_write(db, record)
    return record


# Statut de la carte : un événement de connexion seulement si l'état change.
# Au démarrage, l'état précédent vient du dernier événement de connexion en base (aucun = pas d'événement).
def events_on_status(db, payload):
    global board_status
    if payload not in (b"online", b"offline"):
        print("[status] rejete : online ou offline attendu")
        return
    status = payload.decode()
    try:
        previous = board_status
        if previous is None:
            last = db_last_connection_event(db)
            if last is not None:
                previous = "offline" if last["type"] == "connection_lost" else "online"
        if previous is not None and status != previous:
            events_write(db, {"at": datetime.now(timezone.utc), "type": CONNECTION_EVENTS[status], "source": "server", "image_id": None})
    except PyMongoError as error:
        print(f"[status] base injoignable : {type(error).__name__}")
    board_status = status
