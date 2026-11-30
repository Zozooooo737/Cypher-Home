# Surveillance (P6.3) : commandes reçues sur cypherhome/input (arm, pin), présence détectée par la carte,
# délai de 10 s puis intrusion, état publié retenu sur cypherhome/state.
# surveillance_enabled est gardé en base (config, D7) ; la phase reste en mémoire (idle au démarrage du serveur).
# PIN vérifié en Argon2id contre users.pin_hash ; 5 échecs consécutifs = blocage de 60 s, pendant lequel le délai
# continue (DECISIONS.md, « Serveur (P5.2) »). PIN de la carte refusé : réponse sur cypherhome/pin (D12, P6.3b).
# Consigne réglée aux boutons (setpoint, P6.6) : enregistrée par config_save(), comme depuis le dashboard.
import json
import math
import threading
import time
from datetime import datetime, timezone
from typing import Annotated, Literal
from argon2.exceptions import VerificationError
from pydantic import BaseModel, ConfigDict, Field, TypeAdapter, ValidationError
from pymongo.errors import PyMongoError
from auth import DUMMY_HASH, hasher
from db.database import db_get_account, db_get_config, db_set_surveillance
from events import events_write
from mail import mail_on_intrusion
from photo import photo_clear

STATE_TOPIC = "cypherhome/state"
PIN_TOPIC = "cypherhome/pin"
DELAY_SECONDS = 10
PIN_MAX_FAILURES = 5
PIN_LOCK_SECONDS = 60

# Phase d'alarme : idle, delay (10 s pour saisir le PIN) ou intrusion.
phase = "idle"
delay_timer = None
delay_ends_at = 0.0
pin_failures = 0
pin_locked_until = 0.0
# Un changement d'état à la fois : fil MQTT, fil de la minuterie et dashboard.
state_lock = threading.Lock()


class ArmInput(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    action: Literal["arm"]


# PIN : 4 chiffres parmi 1 à 4 (boutons haut, droite, bas, gauche).
class PinInput(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    action: Literal["pin"]
    pin: str = Field(pattern="^[1-4]{4}$")


# Consigne d'un paramètre réglée aux boutons (P6.6) : consigne seule, nombre ; les règles sont celles de config.py.
class SetpointInput(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    action: Literal["setpoint"]
    param: Literal["temperature", "humidity", "pressure", "gas"]
    field: Literal["setpoint"]
    value: int | float


# Message de cypherhome/input : arm, pin ou setpoint ; action inconnue ou champ inconnu = rejeté.
Input = TypeAdapter(Annotated[ArmInput | PinInput | SetpointInput, Field(discriminator="action")])


def surveillance_event(db, event_type, source):
    events_write(db, {"at": datetime.now(timezone.utc), "type": event_type, "source": source, "image_id": None})


def surveillance_publish_state(client, enabled):
    client.publish(STATE_TOPIC, json.dumps({"surveillance_enabled": enabled, "phase": phase}), qos=1, retain=True)


# À chaque connexion au broker : état republié d'après la base (un broker redémarré a perdu ses messages retenus).
def surveillance_on_connect(client, db):
    with state_lock:
        try:
            surveillance_publish_state(client, db_get_config(db)["surveillance_enabled"])
        except PyMongoError as error:
            print(f"[state] base injoignable, etat non publie : {type(error).__name__}")


# Active la surveillance (carte ou dashboard) et efface la photo à la demande (P7.6) ; déjà active = ignoré.
# True si elle a été activée.
def surveillance_arm(client, db, source):
    with state_lock:
        if not db_set_surveillance(db, True):
            return False
        photo_clear()
        surveillance_event(db, "surveillance_on", source)
        surveillance_publish_state(client, True)
        return True


# Présence détectée par la carte (événement déjà enregistré) : en surveillance et phase idle, délai de 10 s ; sinon rien.
def surveillance_on_presence(client, db):
    global phase, delay_timer, delay_ends_at
    with state_lock:
        try:
            enabled = db_get_config(db)["surveillance_enabled"]
        except PyMongoError as error:
            print(f"[presence] base injoignable, delai non demarre : {type(error).__name__}")
            return
        if not enabled or phase != "idle":
            return
        phase = "delay"
        delay_ends_at = time.monotonic() + DELAY_SECONDS
        surveillance_publish_state(client, True)
        delay_timer = threading.Timer(DELAY_SECONDS, surveillance_delay_expired, args=(client, db))
        delay_timer.daemon = True
        delay_timer.start()


# Fin du délai sans PIN juste : intrusion (événement du serveur), état publié, courriel (P7.5) ; sans effet si le délai a été neutralisé.
def surveillance_delay_expired(client, db):
    global phase
    with state_lock:
        if phase != "delay":
            return
        phase = "intrusion"
        surveillance_event(db, "intrusion", "server")
        surveillance_publish_state(client, True)
        mail_on_intrusion(db)


# PIN saisi sur la carte ou dans le dashboard (essais comptés tous canaux confondus). Renvoie :
# "ignored" hors surveillance (sans vérification ni comptage), "locked" pendant un blocage (sans vérification),
# "rejected" si faux (pin_rejected ; le 5e échec consécutif bloque 60 s ; le délai continue),
# "neutralized" si juste pendant le délai (neutralized seul), "disarmed" si juste en idle ou en intrusion (surveillance_off) ;
# PIN juste : surveillance désactivée, phase idle, état publié.
def surveillance_pin(client, db, pin, source):
    global phase, pin_failures, pin_locked_until
    with state_lock:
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
        db_set_surveillance(db, False)
        neutralized = phase == "delay"
        if neutralized:
            delay_timer.cancel()
        phase = "idle"
        surveillance_event(db, "neutralized" if neutralized else "surveillance_off", source)
        surveillance_publish_state(client, False)
        return "neutralized" if neutralized else "disarmed"


# Réponse à un PIN de la carte refusé (D12), QoS 0, non retenue : locked avec les secondes restantes si un blocage
# est actif (5e échec compris), sinon rejected.
def surveillance_publish_pin(client):
    wait = math.ceil(pin_locked_until - time.monotonic())
    reply = {"result": "locked", "wait": wait} if wait > 0 else {"result": "rejected"}
    client.publish(PIN_TOPIC, json.dumps(reply), qos=0, retain=False)


# Consigne reçue de la carte : tolérance et seuils repris de la base, puis config_save() valide, enregistre
# (config_changed, source board) et republie la config ; refus = une ligne en console.
# Import dans la fonction : config.py importe mqtt_client, qui importe ce module.
def surveillance_setpoint(client, db, command):
    from config import config_save
    values = dict(db_get_config(db)["params"][command.param], setpoint=command.value)
    if not config_save(client, db, command.param, values, "board"):
        print(f"[input] consigne refusee : {command.param} = {command.value}")


# Lecture pour le dashboard (P7.2) : phase, secondes restantes du délai et du blocage du PIN (0 hors délai ou blocage).
def surveillance_status():
    now = time.monotonic()
    return {"phase": phase, "delay_left": max(0.0, delay_ends_at - now), "pin_lock_left": max(0.0, pin_locked_until - now)}


# Message de cypherhome/input (boutons de la carte) : validé, puis arm, pin ou setpoint ; un rejet = une ligne en console,
# sans le PIN.
# PIN refusé ou bloqué : réponse sur cypherhome/pin ; rien pour un PIN juste (l'état change) ou ignoré.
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
        elif command.action == "setpoint":
            surveillance_setpoint(client, db, command)
        elif surveillance_pin(client, db, command.pin, "board") in ("rejected", "locked"):
            surveillance_publish_pin(client)
    except PyMongoError as error:
        print(f"[input] base injoignable : {type(error).__name__}")
