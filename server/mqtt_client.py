# Client MQTT du serveur : compte cypherhome-server (server/.env), abonnement aux mesures, événements, statut et
# commandes de la carte, publication de la config et de l'état de surveillance. paho-mqtt tourne dans son propre fil
# et se reconnecte seul.
import json
import os
from pathlib import Path
import paho.mqtt.client as mqtt
from dotenv import load_dotenv
from pymongo.errors import PyMongoError
from db.database import db_get_config
from events import events_on_message, events_on_status
from mail import mail_on_event
from measures import measures_on_message
from surveillance import surveillance_on_connect, surveillance_on_input, surveillance_on_presence

MEASURES_TOPIC = "cypherhome/measures"
EVENTS_TOPIC = "cypherhome/events"
STATUS_TOPIC = "cypherhome/status"
INPUT_TOPIC = "cypherhome/input"
CONFIG_TOPIC = "cypherhome/config"


# Config de la base publiée retenue (la carte la reçoit à chaque connexion), updated_at en ISO 8601.
# Base injoignable : une ligne en console, la config retenue précédente reste sur le broker.
def mqtt_publish_config(client, db):
    try:
        config = db_get_config(db)
    except PyMongoError as error:
        print(f"[config] base injoignable, config non publiee : {type(error).__name__}")
        return
    config["updated_at"] = config["updated_at"].isoformat()
    client.publish(CONFIG_TOPIC, json.dumps(config), qos=1, retain=True)


# À chaque connexion : abonnements (le broker ne garde pas la session du serveur), config et état de surveillance
# republiés (un broker redémarré a perdu ses messages retenus).
def mqtt_on_connect(client, db, flags, reason_code, properties):
    print(f"[mqtt] connexion : {reason_code}")
    if not reason_code.is_failure:
        client.subscribe([(MEASURES_TOPIC, 0), (EVENTS_TOPIC, 0), (STATUS_TOPIC, 0), (INPUT_TOPIC, 0)])
        mqtt_publish_config(client, db)
        surveillance_on_connect(client, db)


# Carte passée online : config republiée (DECISIONS.md, « Config sur la carte (P5.1) »).
# Présence détectée par la carte : délai de 10 s (surveillance.py) ; fumée et seuil critique : courriel (mail.py).
def mqtt_on_message(client, db, message):
    if message.topic == MEASURES_TOPIC:
        measures_on_message(message.payload)
    elif message.topic == EVENTS_TOPIC:
        event = events_on_message(db, message.payload)
        if event is not None and event["type"] == "presence_detected":
            surveillance_on_presence(client, db)
        elif event is not None:
            mail_on_event(db, event)
    elif message.topic == INPUT_TOPIC:
        surveillance_on_input(client, db, message.payload)
    else:
        events_on_status(db, message.payload)
        if message.payload == b"online":
            mqtt_publish_config(client, db)


# Connexion non bloquante : le serveur démarre même si le broker est arrêté. db est transmis aux fonctions de rappel.
# Renvoie le client : le dashboard publie avec lui ses commandes (armement, PIN).
def mqtt_start(db):
    load_dotenv(Path(__file__).parent / ".env")
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="cypherhome-server", userdata=db)
    client.username_pw_set(os.environ["MQTT_USERNAME"], os.environ["MQTT_PASSWORD"])
    client.on_connect = mqtt_on_connect
    client.on_message = mqtt_on_message
    client.connect_async(os.environ["MQTT_HOST"], int(os.environ["MQTT_PORT"]))
    client.loop_start()
    return client
