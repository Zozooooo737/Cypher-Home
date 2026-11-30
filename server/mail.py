# Courriel d'alerte (P7.5, BONUS) : Gmail en SMTP sur SSL (port 465), mot de passe d'application et adresses dans
# server/.env. Envoi dans un fil à part (ne bloque ni MQTT ni /upload) ; échec = une ligne en console, sans nouvel essai.
import os
import smtplib
import threading
from datetime import datetime, timezone
from email.message import EmailMessage
from pathlib import Path
from zoneinfo import ZoneInfo
from bson import ObjectId
from dotenv import load_dotenv
from pymongo.errors import PyMongoError
from db.database import db_events, db_get_config, db_image

SMTP_HOST = "smtp.gmail.com"
SMTP_PORT = 465
PARIS = ZoneInfo("Europe/Paris")
INTRUSION_WAIT_SECONDS = 20
LABELS = {"temperature": "Température", "humidity": "Humidité", "pressure": "Pression", "gas": "Qualité de l'air",
          "mq2": "Fumée / gaz (MQ-2)"}
DIRECTIONS = {"high": "au-dessus du seuil", "low": "en dessous du seuil"}
# Intrusion dont le courriel attend la photo de détection : minuterie de 20 s et heure de l'intrusion, ou None.
intrusion_timer = None
intrusion_at = None
intrusion_lock = threading.Lock()


# Erreur affichée par son type seul : le message d'erreur SMTP peut reprendre l'adresse ou l'identifiant.
def mail_worker(subject, text, jpeg):
    load_dotenv(Path(__file__).parent / ".env")
    message = EmailMessage()
    message["Subject"] = subject
    message["From"] = os.environ["SMTP_USER"]
    message["To"] = os.environ["MAIL_TO"]
    message.set_content(text)
    if jpeg is not None:
        message.add_attachment(jpeg, maintype="image", subtype="jpeg", filename="detection.jpg")
    try:
        with smtplib.SMTP_SSL(SMTP_HOST, SMTP_PORT, timeout=20) as smtp:
            smtp.login(os.environ["SMTP_USER"], os.environ["SMTP_APP_PASSWORD"])
            smtp.send_message(message)
    except (smtplib.SMTPException, OSError) as error:
        print(f"[mail] envoi echoue : {type(error).__name__}")


# Renvoie le fil lancé (attendu seulement par mail_check.py).
def mail_send(subject, text, jpeg=None):
    thread = threading.Thread(target=mail_worker, args=(subject, text, jpeg), daemon=True)
    thread.start()
    return thread


# Règles d'envoi par type (config.notify_email) ; texte sans donnée sensible (ni PIN, ni identifiants).
def mail_enabled(db, kind):
    try:
        return db_get_config(db)["notify_email"][kind]
    except PyMongoError as error:
        print(f"[mail] base injoignable, courriel {kind} non envoye : {type(error).__name__}")
        return False


def mail_paris_time(at):
    return at.astimezone(PARIS).strftime("%d/%m/%Y %H:%M:%S")


# smoke_gas et critical reçus de la carte (événement déjà validé et écrit) : courriel aussitôt, sans image.
def mail_on_event(db, event):
    kind = event["type"]
    if kind not in ("smoke_gas", "critical") or not mail_enabled(db, kind):
        return
    lines = [f"Paramètre : {LABELS.get(event.get('param'), '-')}", f"Valeur : {event.get('value', '-')}"]
    if kind == "critical":
        lines.append(f"Sens : {DIRECTIONS.get(event.get('details'), '-')}")
    lines.append(f"Heure (Paris) : {mail_paris_time(event['at'])}")
    title = "Fumée / gaz détecté" if kind == "smoke_gas" else "Seuil critique dépassé"
    mail_send(f"Cypher Home : {title}", "\n".join(lines))


def mail_intrusion_send(at, jpeg):
    image = "Photo de détection en pièce jointe." if jpeg is not None else "Image indisponible."
    mail_send("Cypher Home : intrusion", f"Intrusion à {mail_paris_time(at)} (heure de Paris).\n{image}", jpeg)


# Intrusion : photo déjà rattachée au dernier presence_detected = envoi aussitôt ; sinon attente de la photo
# (mail_intrusion_flush appelé par upload.py) ou de la fin des 20 s.
def mail_on_intrusion(db):
    global intrusion_timer, intrusion_at
    if not mail_enabled(db, "intrusion"):
        return
    at = datetime.now(timezone.utc)
    try:
        presence = db_events(db, ["presence_detected"], 1)
        image_id = presence[0].get("image_id") if presence else None
        jpeg = db_image(db, ObjectId(image_id)) if image_id is not None else None
    except PyMongoError as error:
        print(f"[mail] base injoignable, photo de detection non lue : {type(error).__name__}")
        jpeg = None
    if jpeg is not None:
        mail_intrusion_send(at, jpeg)
        return
    with intrusion_lock:
        intrusion_at = at
        intrusion_timer = threading.Timer(INTRUSION_WAIT_SECONDS, mail_intrusion_flush, args=(None,))
        intrusion_timer.daemon = True
        intrusion_timer.start()


# Photo de détection rattachée (jpeg) ou fin des 20 s (None) : envoie le courriel en attente, s'il y en a un ;
# un seul courriel par intrusion.
def mail_intrusion_flush(jpeg):
    global intrusion_timer
    with intrusion_lock:
        if intrusion_timer is None:
            return
        intrusion_timer.cancel()
        intrusion_timer = None
        at = intrusion_at
    mail_intrusion_send(at, jpeg)
