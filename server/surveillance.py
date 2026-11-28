# Surveillance (P6.3) : commandes reçues sur cypherhome/input (arm, pin), état publié retenu sur cypherhome/state.
# surveillance_enabled est gardé en base (config, D7) ; la phase reste en mémoire (idle au démarrage du serveur).
# PIN vérifié en Argon2id contre users.pin_hash ; 5 échecs consécutifs = blocage de 60 s (DECISIONS.md, « Serveur (P5.2) »).
import json
import time
from datetime import datetime, timezone
from typing import Annotated, Literal
from argon2.exceptions import VerificationError
from pydantic import BaseModel, ConfigDict, Field, TypeAdapter, ValidationError
from pymongo.errors import PyMongoError
from auth import DUMMY_HASH, hasher
from db.database import db_get_account, db_get_config, db_set_surveillance
from events import events_write

STATE_TOPIC = "cypherhome/state"
PIN_MAX_FAILURES = 5
PIN_LOCK_SECONDS = 60

# Phase d'alarme : toujours idle jusqu'au délai de 10 s et à l'intrusion (sous-étape 5).
phase = "idle"
pin_failures = 0
pin_locked_until = 0.0


class ArmInput(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    action: Literal["arm"]


# PIN : 4 chiffres parmi 1 à 4 (boutons haut, droite, bas, gauche).
class PinInput(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    action: Literal["pin"]
    pin: str = Field(pattern="^[1-4]{4}$")


# Message de cypherhome/input : arm ou pin (setpoint en P6.6) ; action inconnue ou champ inconnu = rejeté.
Input = TypeAdapter(Annotated[ArmInput | PinInput, Field(discriminator="action")])


def surveillance_event(db, event_type, source):
    events_write(db, {"at": datetime.now(timezone.utc), "type": event_type, "source": source, "image_id": None})


def surveillance_publish_state(client, enabled):
    client.publish(STATE_TOPIC, json.dumps({"surveillance_enabled": enabled, "phase": phase}), qos=1, retain=True)


# À chaque connexion au broker : état republié d'après la base (un broker redémarré a perdu ses messages retenus).
def surveillance_on_connect(client, db):
    try:
        surveillance_publish_state(client, db_get_config(db)["surveillance_enabled"])
    except PyMongoError as error:
        print(f"[state] base injoignable, etat non publie : {type(error).__name__}")


# Active la surveillance (carte, puis dashboard en P7.2) ; déjà active = ignoré. True si elle a été activée.
def surveillance_arm(client, db, source):
    if not db_set_surveillance(db, True):
        return False
    surveillance_event(db, "surveillance_on", source)
    surveillance_publish_state(client, True)
    return True


# PIN saisi sur la carte, ou dans le dashboard en P7.2 (essais comptés tous canaux confondus). Renvoie :
# "ignored" hors surveillance (sans vérification ni comptage), "locked" pendant un blocage (sans vérification),
# "rejected" si faux (pin_rejected ; le 5e échec consécutif bloque 60 s), "disarmed" si juste (surveillance_off, état publié).
def surveillance_pin(client, db, pin, source):
    global pin_failures, pin_locked_until
    if not db_get_config(db)["surveillance_enabled"]:
        return "ignored"
    now = time.monotonic()
    if now < pin_locked_until:
        print("[pin] bloque, essai refuse")
        return "locked"
    account = db_get_account(db)
    try:
        hasher.verify(DUMMY_HASH if account is None else account["pin_hash"], pin)
    except VerificationError:
        pin_failures += 1
        if pin_failures >= PIN_MAX_FAILURES:
            pin_failures = 0
            pin_locked_until = now + PIN_LOCK_SECONDS
        surveillance_event(db, "pin_rejected", source)
        return "rejected"
    pin_failures = 0
    if db_set_surveillance(db, False):
        surveillance_event(db, "surveillance_off", source)
        surveillance_publish_state(client, False)
    return "disarmed"


# Message de cypherhome/input (boutons de la carte) : validé, puis arm ou pin ; un rejet = une ligne en console, sans le PIN.
def surveillance_on_input(client, db, payload):
    try:
        command = Input.validate_json(payload)
    except ValidationError as error:
        first = error.errors()[0]
        print(f"[input] rejete : {'.'.join(map(str, first['loc']))} {first['msg']}")
        return
    try:
        if command.action == "arm":
            surveillance_arm(client, db, "board")
        else:
            surveillance_pin(client, db, command.pin, "board")
    except PyMongoError as error:
        print(f"[input] base injoignable : {type(error).__name__}")
