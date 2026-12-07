# Mesures reçues sur cypherhome/measures : validation stricte, dernière mesure gardée en mémoire,
# écriture en base toutes les 30 s (DECISIONS.md, « Serveur (P5.2) » et modèle D7).
import time
from datetime import datetime, timedelta, timezone
from typing import Annotated, Literal
from pydantic import AfterValidator, BaseModel, ConfigDict, Field, ValidationError
from pymongo.errors import PyMongoError
from db.database import db_insert_measure

WRITE_PERIOD_SECONDS = 30


# Heure NTP de la carte : UTC obligatoire (Z ou +00:00) ; sans fuseau ou autre décalage = rejeté.
def utc_required(value):
    if value.utcoffset() != timedelta(0):
        raise ValueError("UTC obligatoire")
    return value


UtcDatetime = Annotated[datetime, AfterValidator(utc_required)]


# Format du message : champ inconnu, type faux ou valeur hors plage = message entier rejeté.
# mq2_raw est absent pendant le préchauffage, les champs battery_* sans batterie (jauge MAX17048, mode USB-C ; bornes = plage de la puce) ; air_quality_pct (indice calculé par la carte, P6.8) est facultatif :
# une carte pas encore reflashée ou un message de test sans ce champ reste accepté ; states sert à l'affichage et
# n'est pas enregistré.
class Measure(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, allow_inf_nan=False)
    measured_at: UtcDatetime
    temperature_c: float = Field(ge=-40, le=85)
    humidity_pct: float = Field(ge=0, le=100)
    pressure_hpa: float = Field(ge=300, le=1100)
    gas_ohm: float = Field(gt=0)
    air_quality_pct: int | None = Field(default=None, ge=0, le=100)
    mq2_raw: int | None = Field(default=None, ge=0, le=16383)
    battery_pct: int | None = Field(default=None, ge=0, le=100)
    battery_v: float | None = Field(default=None, ge=0, le=5.12)
    battery_rate_pct_h: float | None = Field(default=None, ge=-6816, le=6816)
    states: dict[Literal["temperature", "humidity", "pressure", "gas"], Literal["ok", "out", "critical"]] | None = None


# Dernière mesure valide et son heure de réception, partagée entre le fil MQTT et le fil d'écriture.
latest = None


# Appelée pour chaque message MQTT : la mesure valide remplace la précédente ; un rejet = une ligne en console.
def measures_on_message(payload):
    global latest
    try:
        latest = (Measure.model_validate_json(payload), datetime.now(timezone.utc))
    except ValidationError as error:
        first = error.errors()[0]
        print(f"[measures] rejete : {'.'.join(map(str, first['loc']))} {first['msg']}")


# Dernière mesure valide en mémoire, states et received_at compris, ou None : lecture pour le dashboard.
def measures_latest():
    current = latest
    if current is None:
        return None
    measure, received_at = current
    return {**measure.model_dump(exclude_none=True), "received_at": received_at}


# Fil d'écriture : toutes les 30 s, enregistre la dernière mesure si elle n'a pas déjà été écrite.
# Base injoignable : une ligne en console, nouvel essai au cycle suivant avec la mesure la plus récente.
def measures_writer(db):
    written = None
    while True:
        time.sleep(WRITE_PERIOD_SECONDS)
        current = latest
        if current is not None and current is not written:
            measure, received_at = current
            try:
                db_insert_measure(db, {**measure.model_dump(exclude={"states"}, exclude_none=True), "received_at": received_at})
                written = current
            except PyMongoError as error:
                print(f"[measures] base injoignable, nouvel essai dans {WRITE_PERIOD_SECONDS} s : {type(error).__name__}")
