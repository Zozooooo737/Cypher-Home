# Client MQTT du serveur : compte cypherhome-server (server/.env), abonnement aux mesures, événements et statut.
# paho-mqtt tourne dans son propre fil et se reconnecte seul si le broker est absent ou redémarre.
import os
from pathlib import Path
import paho.mqtt.client as mqtt
from dotenv import load_dotenv
from events import events_on_message, events_on_status
from measures import measures_on_message

MEASURES_TOPIC = "cypherhome/measures"
EVENTS_TOPIC = "cypherhome/events"
STATUS_TOPIC = "cypherhome/status"


# Abonnement refait à chaque connexion : le broker ne garde pas la session du serveur.
def mqtt_on_connect(client, db, flags, reason_code, properties):
    print(f"[mqtt] connexion : {reason_code}")
    if not reason_code.is_failure:
        client.subscribe([(MEASURES_TOPIC, 0), (EVENTS_TOPIC, 0), (STATUS_TOPIC, 0)])


def mqtt_on_message(client, db, message):
    if message.topic == MEASURES_TOPIC:
        measures_on_message(message.payload)
    elif message.topic == EVENTS_TOPIC:
        events_on_message(db, message.payload)
    else:
        events_on_status(db, message.payload)


# Connexion non bloquante : le serveur démarre même si le broker est arrêté. db est transmis aux fonctions de rappel.
def mqtt_start(db):
    load_dotenv(Path(__file__).parent / ".env")
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="cypherhome-server", userdata=db)
    client.username_pw_set(os.environ["MQTT_USERNAME"], os.environ["MQTT_PASSWORD"])
    client.on_connect = mqtt_on_connect
    client.on_message = mqtt_on_message
    client.connect_async(os.environ["MQTT_HOST"], int(os.environ["MQTT_PORT"]))
    client.loop_start()
