# Réglages du dashboard (P7.3) et des boutons de la carte (P6.6) : validation, écriture du document config, un
# config_changed par champ modifié (source = origine du réglage),
# puis config republiée retenue sur cypherhome/config (la carte l'applique, P6.1).
import math
from datetime import datetime, timezone
from db.database import db_get_config, db_set_config
from events import events_write
from mqtt_client import mqtt_publish_config

FIELDS = ("setpoint", "tolerance", "critical_low", "critical_high")
MQ2_FIELDS = ("mq2_alert", "mq2_release")
MQ2_MAX = 16383
# Plages de P5.2 ; gas = indice de qualité de l'air en % (P6.8).
RANGES = {"temperature": (-40, 85), "humidity": (0, 100), "pressure": (300, 1100), "gas": (0, 100)}


# Consigne retirée : les 4 champs à None. Sinon : nombres, consigne et seuils dans la plage, tolérance > 0 et
# critique bas < consigne − tolérance < consigne + tolérance < critique haut (seuils critiques facultatifs).
def config_param_valid(param, values):
    if set(values) != set(FIELDS):
        return False
    if any(v is not None and (type(v) not in (int, float) or not math.isfinite(v)) for v in values.values()):
        return False
    setpoint, tolerance, low, high = (values[field] for field in FIELDS)
    if setpoint is None:
        return tolerance is None and low is None and high is None
    if tolerance is None or tolerance <= 0:
        return False
    minimum, maximum = RANGES[param]
    chain = [v for v in (low, setpoint - tolerance, setpoint + tolerance, high) if v is not None]
    return (all(minimum <= v <= maximum for v in (setpoint, low, high) if v is not None)
            and all(a < b for a, b in zip(chain, chain[1:])))


# Seuils du MQ-2 : entiers de 0 à 16 383, fin d'alerte < seuil d'alerte.
def config_mq2_valid(values):
    return (set(values) == set(MQ2_FIELDS) and all(type(v) is int and 0 <= v <= MQ2_MAX for v in values.values())
            and values["mq2_release"] < values["mq2_alert"])


# target = un paramètre ou "mq2" ; values = tous ses champs ; source = "dashboard" ou "board".
# False si refusé, True si enregistré ou inchangé.
def config_save(client, db, target, values, source):
    if not (config_mq2_valid(values) if target == "mq2" else target in RANGES and config_param_valid(target, values)):
        return False
    config = db_get_config(db)
    old = config if target == "mq2" else config["params"][target]
    changed = {field: value for field, value in values.items() if old[field] != value}
    if changed:
        prefix = "" if target == "mq2" else f"params.{target}."
        db_set_config(db, {prefix + field: value for field, value in changed.items()})
        now = datetime.now(timezone.utc)
        for field, value in changed.items():
            events_write(db, {"at": now, "type": "config_changed", "source": source, "param": target,
                              "image_id": None, "details": {"field": field, "old": old[field], "new": value}})
        mqtt_publish_config(client, db)
    return True
