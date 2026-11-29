# Serveur Cypher Home : FastAPI (port 8000), dashboard NiceGUI et client MQTT dans un seul processus
# (DECISIONS.md, « Serveur (P5.2) » et « Dashboard (P7) »).
# Lancement depuis server/, .venv activé : python main.py
import threading
import uvicorn
from fastapi import FastAPI
from db.database import db_connect, db_init
from measures import measures_writer
from mqtt_client import mqtt_start
from api import router as api_router
from auth import form_router, router as auth_router
from dashboard.home import dashboard_start
from upload import router as upload_router

app = FastAPI()
app.include_router(upload_router)
app.include_router(auth_router)
app.include_router(form_router)
app.include_router(api_router)

# Démarrage : base initialisée (partagée avec les routes par app.state), fil d'écriture des mesures, client MQTT,
# dashboard (monté après les routes, qui restent prioritaires), puis HTTP sur toutes les interfaces.
if __name__ == "__main__":
    db = db_connect()
    db_init(db)
    app.state.db = db
    threading.Thread(target=measures_writer, args=(db,), daemon=True).start()
    client = mqtt_start(db)
    dashboard_start(app, db, client)
    uvicorn.run(app, host="0.0.0.0", port=8000)
