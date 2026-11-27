# Serveur Cypher Home : FastAPI (port 8000) et client MQTT dans un seul processus (DECISIONS.md, « Serveur (P5.2) »).
# Lancement depuis server/, .venv activé : python main.py
import threading
import uvicorn
from fastapi import FastAPI
from db.database import db_connect, db_init
from measures import measures_writer
from mqtt_client import mqtt_start

app = FastAPI()

# Démarrage : base initialisée, fil d'écriture des mesures, client MQTT, puis HTTP sur toutes les interfaces.
if __name__ == "__main__":
    db = db_connect()
    db_init(db)
    threading.Thread(target=measures_writer, args=(db,), daemon=True).start()
    mqtt_start(db)
    uvicorn.run(app, host="0.0.0.0", port=8000)
