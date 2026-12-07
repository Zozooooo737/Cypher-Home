# Fenêtre « Trafic » (launch/traffic.ps1) : messages MQTT de cypherhome/# en direct, avec l'heure, le sens (carte → serveur
# ou serveur → carte) et un résumé lisible ; PIN jamais affiché. Lecture seule : ne publie rien. Compte MQTT du serveur
# (server/.env), identifiant de client distinct pour ne pas déconnecter le serveur. Lancement depuis server/ : python traffic.py
import json
import os
from datetime import datetime
from pathlib import Path
import paho.mqtt.client as mqtt
from dotenv import load_dotenv

CYAN, MAGENTA, RED, DIM, RESET = "\033[96m", "\033[95m", "\033[91m", "\033[2m", "\033[0m"
ARROWS = {"board": f"{CYAN}carte → serveur{RESET}", "server": f"{MAGENTA}serveur → carte{RESET}"}
# Sujet -> sens et nom affiché (DECISIONS.md, « Sujets MQTT (P5.1) »).
TOPICS = {
    "cypherhome/measures": ("board", "mesures"),
    "cypherhome/events": ("board", "événement"),
    "cypherhome/input": ("board", "saisie"),
    "cypherhome/status": ("board", "statut"),
    "cypherhome/config": ("server", "config"),
    "cypherhome/state": ("server", "état"),
    "cypherhome/pin": ("server", "réponse PIN"),
    "cypherhome/command": ("server", "commande"),
}
PARAMS = {"temperature": "température", "humidity": "humidité", "pressure": "pression", "gas": "air"}
STATES = {"out": "hors tolérance", "critical": "critique"}


def traffic_measures(m):
    parts = [f"T {m['temperature_c']:.1f} °C", f"H {m['humidity_pct']:.1f} %", f"P {m['pressure_hpa']:.0f} hPa"]
    for key, text in (("air_quality_pct", "air {} %"), ("mq2_raw", "MQ-2 {}"), ("battery_pct", "batterie {} %")):
        if key in m:
            parts.append(text.format(m[key]))
    parts += [f"{RED}{PARAMS.get(param, param)} {STATES.get(state, state)}{RESET}"
              for param, state in m.get("states", {}).items() if state != "ok"]
    return " · ".join(parts)


def traffic_config(c):
    params = c["params"]
    parts = [f"{label} {params[key]['setpoint']} ± {params[key]['tolerance']}"
             for key, label in (("temperature", "T"), ("humidity", "H"), ("gas", "air"))]
    return " · ".join(parts + [f"MQ-2 {c['mq2_alert']}/{c['mq2_release']}"])


def traffic_input(i):
    if i["action"] == "pin":
        return "PIN ****"
    if i["action"] == "setpoint":
        return f"consigne {i['param']}.{i['field']} = {i['value']}"
    return {"arm": "armement"}.get(i["action"], i["action"])


# Résumé d'un message ; message mal formé (rejeté aussi par le serveur) = sa taille seule, jamais son contenu (PIN).
def traffic_summary(topic, payload):
    try:
        if topic == "cypherhome/status":
            return {b"online": "en ligne", b"offline": "hors ligne"}[payload]
        data = json.loads(payload)
        if topic == "cypherhome/measures":
            return traffic_measures(data)
        if topic == "cypherhome/events":
            return " · ".join(str(data[k]) for k in ("type", "param", "value", "details") if data.get(k) is not None)
        if topic == "cypherhome/input":
            return traffic_input(data)
        if topic == "cypherhome/config":
            return traffic_config(data)
        if topic == "cypherhome/state":
            return f"surveillance {'active' if data['surveillance_enabled'] else 'inactive'} · phase {data['phase']}"
        if topic == "cypherhome/pin":
            return "PIN refusé" if data["result"] == "rejected" else f"bloqué {data['wait']} s"
        if topic == "cypherhome/command":
            return {"photo": "demande de photo"}.get(data["action"], data["action"])
    except (KeyError, TypeError, ValueError, AttributeError):
        pass
    return f"{RED}message non reconnu ({len(payload)} octets){RESET}"


def traffic_on_connect(client, userdata, flags, reason_code, properties):
    print(f"  [trafic] connexion au broker : {reason_code}\n")
    if not reason_code.is_failure:
        client.subscribe("cypherhome/#")


def traffic_on_disconnect(client, userdata, flags, reason_code, properties):
    print(f"  {RED}[trafic] broker perdu : {reason_code}{RESET}")


# Message retenu (renvoyé par le broker à l'abonnement, pas envoyé à l'instant) : marqué « retenu ».
def traffic_on_message(client, userdata, message):
    direction, name = TOPICS.get(message.topic, (None, message.topic))
    arrow = ARROWS.get(direction, f"{DIM}?{RESET}")
    retained = f" {DIM}(retenu){RESET}" if message.retain else ""
    print(f"  {DIM}{datetime.now():%H:%M:%S}{RESET}  {arrow}  {name:<12} {traffic_summary(message.topic, message.payload)}"
          f"{retained}")


if __name__ == "__main__":
    load_dotenv(Path(__file__).parent / ".env")
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="cypherhome-traffic")
    client.username_pw_set(os.environ["MQTT_USERNAME"], os.environ["MQTT_PASSWORD"])
    client.on_connect = traffic_on_connect
    client.on_disconnect = traffic_on_disconnect
    client.on_message = traffic_on_message
    client.connect_async(os.environ["MQTT_HOST"], int(os.environ["MQTT_PORT"]))
    try:
        client.loop_forever(retry_first_connection=True)
    except KeyboardInterrupt:
        pass
