# Accès à MongoDB : connexion avec le compte applicatif et initialisation de la base (modèle D7).
import os
from datetime import datetime, timezone
from pathlib import Path

from bson import ObjectId
from dotenv import load_dotenv
from pymongo import MongoClient

DB_NAME = "cypherhome"

# Expiration des mesures, événements et images : 30 jours (index TTL, D7).
RETENTION_SECONDS = 30 * 24 * 3600

# Document config créé au premier démarrage (valeurs initiales de D7).
# Pression : sans consigne (affichée seulement) ; gaz : indice de qualité de l'air en % (P6.8), sans critique haut
# (indice plafonné à 100). Écran (P6.6, BONUS) : jamais en veille, veille = écran éteint, mode environnement inactif.
DEFAULT_CONFIG = {
    "params": {
        "temperature": {"setpoint": 20, "tolerance": 1, "critical_low": 5, "critical_high": 35},
        "humidity": {"setpoint": 50, "tolerance": 5, "critical_low": 20, "critical_high": 80},
        "pressure": {"setpoint": None, "tolerance": None, "critical_low": None, "critical_high": None},
        "gas": {"setpoint": 100, "tolerance": 25, "critical_low": 50, "critical_high": None},
    },
    "mq2_alert": 3000,
    "mq2_release": 2500,
    "surveillance_enabled": False,
    "screen_sleep_s": 0,
    "screen_sleep_mode": "off",
    "eco_mode": False,
    "notify_email": {"intrusion": True, "smoke_gas": False, "critical": False},
}


# Connexion avec le compte applicatif lu dans server/.env (readWrite sur cypherhome seulement).
# tz_aware : dates lues en UTC avec leur fuseau (sinon PyMongo les rend sans fuseau, ambiguës en JSON).
def db_connect():
    load_dotenv(Path(__file__).parent.parent / ".env")
    client = MongoClient(
        host=os.environ["MONGO_HOST"],
        port=int(os.environ["MONGO_PORT"]),
        username=os.environ["MONGO_APP_USERNAME"],
        password=os.environ["MONGO_APP_PASSWORD"],
        authSource=DB_NAME,
        tz_aware=True,
    )
    return client[DB_NAME]


# Index et document config ; idempotent : ne crée que ce qui manque, ne modifie rien d'existant.
def db_init(db):
    db.measures.create_index("received_at", expireAfterSeconds=RETENTION_SECONDS)
    db.events.create_index("at", expireAfterSeconds=RETENTION_SECONDS)
    db.images.create_index("received_at", expireAfterSeconds=RETENTION_SECONDS)
    db.users.create_index("username", unique=True)
    db.config.update_one(
        {},
        {"$setOnInsert": {**DEFAULT_CONFIG, "updated_at": datetime.now(timezone.utc)}},
        upsert=True,
    )
    # notify_email (P7.5) ajouté à un document config plus ancien, sans toucher aux autres champs.
    db.config.update_one({"notify_email": {"$exists": False}}, {"$set": {"notify_email": DEFAULT_CONFIG["notify_email"]}})


# Remise à zéro (mise en service, setup_account.py) : vide les 5 collections, index conservés, puis recrée le
# document config avec les valeurs initiales ; renvoie le nombre de documents supprimés par collection.
def db_reset(db):
    deleted = {name: db[name].delete_many({}).deleted_count for name in ("measures", "events", "images", "users", "config")}
    db_init(db)
    return deleted


# Enregistre une mesure déjà validée (champs de D7, received_at compris).
def db_insert_measure(db, measure):
    db.measures.insert_one(measure)


# Enregistre un événement déjà validé (champs de D7).
def db_insert_event(db, event):
    db.events.insert_one(event)


# Enregistre une photo déjà contrôlée (champs de D7) ; renvoie son identifiant.
def db_insert_image(db, image):
    return db.images.insert_one(image).inserted_id


# Rattache l'image à l'événement event_type le plus récent sans image survenu depuis since ; renvoie l'événement, ou None.
def db_attach_image(db, event_type, since, image_id):
    return db.events.find_one_and_update(
        {"type": event_type, "image_id": None, "at": {"$gte": since}},
        {"$set": {"image_id": image_id}},
        sort=[("at", -1)],
    )


# Dernier connection_lost ou connection_restored, ou None : état de la carte avant le démarrage du serveur.
def db_last_connection_event(db):
    return db.events.find_one({"type": {"$in": ["connection_lost", "connection_restored"]}}, sort=[("at", -1)])


# Document config unique (D7), sans _id.
def db_get_config(db):
    return db.config.find_one({}, {"_id": 0})


# Met à jour des champs déjà validés de config (chemins pointés, ex. params.temperature.setpoint) et updated_at.
def db_set_config(db, fields):
    db.config.update_one({}, {"$set": {**fields, "updated_at": datetime.now(timezone.utc)}})


# Met surveillance_enabled de config à enabled ; True si la valeur a changé, False si elle y était déjà.
def db_set_surveillance(db, enabled):
    return db.config.update_one({"surveillance_enabled": not enabled}, {"$set": {"surveillance_enabled": enabled}}).modified_count == 1


# Compte unique (D7), ou None : son pin_hash sert à vérifier le PIN, son email à adresser les courriels.
def db_get_account(db):
    return db.users.find_one({})


# Compte du dashboard qui porte cet identifiant, ou None.
def db_get_user(db, username):
    return db.users.find_one({"username": username})


# Compte unique (D7) : remplace le compte existant, quel que soit son identifiant.
def db_save_user(db, user):
    db.users.replace_one({}, user, upsert=True)


# Lecture pour le dashboard : mesures dont measured_at est dans [since, until[, de la plus ancienne à la plus récente.
def db_measures_between(db, since, until):
    return list(db.measures.find({"measured_at": {"$gte": since, "$lt": until}}, {"_id": 0}).sort("measured_at", 1))


# Dernière mesure enregistrée, ou None : dernière communication connue après un redémarrage du serveur.
def db_last_measure(db):
    return db.measures.find_one({}, {"_id": 0}, sort=[("received_at", -1)])


# Derniers événements, du plus récent au plus ancien, des types donnés (tous si types vaut None).
# before = (at, _id) du dernier événement déjà lu : seulement les suivants (« Plus anciens » du dashboard) ;
# _id départage les événements de même heure (plusieurs config_changed d'un même enregistrement).
# Identifiants convertis en texte pour le JSON.
def db_events(db, types, limit, before=None):
    query = {} if types is None else {"type": {"$in": types}}
    if before is not None:
        at, event_id = before
        query["$or"] = [{"at": {"$lt": at}}, {"at": at, "_id": {"$lt": ObjectId(event_id)}}]
    events = []
    for event in db.events.find(query).sort([("at", -1), ("_id", -1)]).limit(limit):
        event["_id"] = str(event["_id"])
        if event.get("image_id") is not None:
            event["image_id"] = str(event["image_id"])
        events.append(event)
    return events


# Octets JPEG de l'image, ou None si elle n'existe pas (ou a expiré).
def db_image(db, image_id):
    image = db.images.find_one({"_id": image_id}, {"jpeg": 1})
    return None if image is None else image["jpeg"]
