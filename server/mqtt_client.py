# Client MQTT du serveur : compte cypherhome-server (server/.env), abonnement aux mesures.
# paho-mqtt tourne dans son propre fil et se reconnecte seul si le broker est absent ou redémarre.
import os
from pathlib import Path
import paho.mqtt.client as mqtt
from dotenv import load_dotenv
from measures import measures_on_message

MEASURES_TOPIC = "cypherhome/measures"


# Abonnement refait à chaque connexion : le broker ne garde pas la session du serveur.
def mqtt_on_connect(client, userdata, flags, reason_code, properties):
    print(f"[mqtt] connexion : {reason_code}")
    if not reason_code.is_failure:
        client.subscribe(MEASURES_TOPIC)


def mqtt_on_message(client, userdata, message):
    measures_on_message(message.payload)


# Connexion non bloquante : le serveur démarre même si le broker est arrêté.
def mqtt_start():
    load_dotenv(Path(__file__).parent / ".env")
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="cypherhome-server")
    client.username_pw_set(os.environ["MQTT_USERNAME"], os.environ["MQTT_PASSWORD"])
    client.on_connect = mqtt_on_connect
    client.on_message = mqtt_on_message
    client.connect_async(os.environ["MQTT_HOST"], int(os.environ["MQTT_PORT"]))
    client.loop_start()
