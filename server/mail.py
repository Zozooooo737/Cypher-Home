# Courriel d'alerte (P7.5, BONUS) : Gmail en SMTP sur SSL (port 465), expéditeur et mot de passe d'application dans
# server/.env, destinataire = courriel du compte (users.email, saisi par setup_account.py). Envoi dans un fil à part (ne bloque ni MQTT ni /upload) ; échec = une ligne en console, sans nouvel essai.
# Message en HTML (en-tête avec le logo, tableau, photo affichée dans le message) avec une version texte de secours.
import html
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
from db.database import db_events, db_get_account, db_get_config, db_image

SMTP_HOST = "smtp.gmail.com"
SMTP_PORT = 465
PARIS = ZoneInfo("Europe/Paris")
INTRUSION_WAIT_SECONDS = 20
LABELS = {"temperature": "Température", "humidity": "Humidité", "pressure": "Pression", "gas": "Qualité de l'air",
          "mq2": "Fumée / gaz (MQ-2)"}
UNITS = {"temperature": " °C", "humidity": " %", "pressure": " hPa", "gas": " %"}
DIRECTIONS = {"high": "au-dessus du seuil critique haut", "low": "en dessous du seuil critique bas"}
# Même style pour tous les courriels : en-tête sombre du dashboard (logo, « Cypher Home » en blanc), titre en rouge.
RED = "#da3633"
LOGO = (Path(__file__).parent / "dashboard" / "apple-touch-icon.png").read_bytes()
FOOTER = "Courriel automatique de Cypher Home. Types de courriels réglables dans le tableau de bord : Paramètres."
# Intrusion dont le courriel attend la photo de détection : minuterie de 20 s et heure de l'intrusion, ou None.
intrusion_timer = None
intrusion_at = None
intrusion_to = None
intrusion_lock = threading.Lock()


# rows = lignes (libellé, valeur). Mise en page en tableaux (seule forme rendue partout) ; aucun fond hors de l'en-tête
# (la messagerie l'adapte à son mode sombre) ; logo et photo liés au HTML (cid), photo centrée sous le tableau et
# téléchargeable sous detection.jpg.
def mail_message(title, rows, jpeg):
    message = EmailMessage()
    message["Subject"] = f"Cypher Home : {title}"
    message.set_content("\n".join([title, ""] + [f"{label} : {value}" for label, value in rows] + ["", FOOTER]))
    cells = "".join(f'<tr><td style="padding:6px 24px 6px 0;color:#57606a">{html.escape(label)}</td>'
                    f'<td style="padding:6px 0;font-weight:600">{html.escape(str(value))}</td></tr>' for label, value in rows)
    image = ('<tr><td align="center" style="padding:0 24px 24px"><img src="cid:detection" alt="Photo de détection" '
             'width="510" style="display:block;margin:0 auto;width:100%;max-width:510px;height:auto;border-radius:8px">'
             '</td></tr>') if jpeg is not None else ""
    message.add_alternative(
        '<table role="presentation" width="100%" cellpadding="0" cellspacing="0">'
        '<tr><td align="center" style="padding:24px 12px">'
        '<table role="presentation" width="560" cellpadding="0" cellspacing="0" style="width:100%;max-width:560px;'
        'border:1px solid #d0d7de;border-radius:12px;border-collapse:separate;overflow:hidden;'
        'font-family:Segoe UI,Helvetica,Arial,sans-serif;color:#24292f">'
        '<tr><td style="background:#0d1117;padding:14px 24px">'
        '<img src="cid:logo" alt="" width="36" height="36" style="vertical-align:middle;border-radius:8px">'
        '<span style="vertical-align:middle;margin-left:10px;color:#ffffff;font-size:18px;font-weight:700">'
        'Cypher Home</span></td></tr>'
        f'<tr><td style="padding:24px"><h2 style="margin:0 0 12px;font-size:20px;color:{RED}">{html.escape(title)}</h2>'
        f'<table role="presentation" cellpadding="0" cellspacing="0">{cells}</table></td></tr>{image}'
        f'<tr><td style="padding:16px 24px;border-top:1px solid #d0d7de;font-size:12px;color:#57606a">{FOOTER}</td></tr>'
        '</table></td></tr></table>', subtype="html")
    page = message.get_payload()[1]
    page.add_related(LOGO, maintype="image", subtype="png", cid="<logo>")
    if jpeg is not None:
        page.add_related(jpeg, maintype="image", subtype="jpeg", cid="<detection>", filename="detection.jpg")
    return message


# Erreur affichée par son type seul : le message d'erreur SMTP peut reprendre l'adresse ou l'identifiant.
def mail_worker(to, title, rows, jpeg):
    load_dotenv(Path(__file__).parent / ".env")
    message = mail_message(title, rows, jpeg)
    message["From"] = os.environ["SMTP_USER"]
    message["To"] = to
    try:
        with smtplib.SMTP_SSL(SMTP_HOST, SMTP_PORT, timeout=20) as smtp:
            smtp.login(os.environ["SMTP_USER"], os.environ["SMTP_APP_PASSWORD"])
            smtp.send_message(message)
    except (smtplib.SMTPException, OSError) as error:
        print(f"[mail] envoi echoue : {type(error).__name__}")


# Renvoie le fil lancé (attendu seulement par mail_check.py).
def mail_send(to, title, rows, jpeg=None):
    thread = threading.Thread(target=mail_worker, args=(to, title, rows, jpeg), daemon=True)
    thread.start()
    return thread


# Règles d'envoi par type (config.notify_email) ; texte sans donnée sensible (ni PIN, ni identifiants).
# Destinataire si le type est coché et le compte a un courriel, sinon None (aucun envoi).
def mail_recipient(db, kind):
    try:
        if not db_get_config(db)["notify_email"][kind]:
            return None
        account = db_get_account(db)
    except PyMongoError as error:
        print(f"[mail] base injoignable, courriel {kind} non envoye : {type(error).__name__}")
        return None
    return None if account is None else account.get("email")


def mail_paris_time(at):
    return at.astimezone(PARIS).strftime("%d/%m/%Y à %H:%M:%S")


# smoke_gas et critical reçus de la carte (événement déjà validé et écrit) : courriel aussitôt, sans image.
def mail_on_event(db, event):
    kind = event["type"]
    if kind not in ("smoke_gas", "critical"):
        return
    to = mail_recipient(db, kind)
    if to is None:
        return
    param = event.get("param")
    value = event.get("value")
    rows = [("Paramètre", LABELS.get(param, "—")),
            ("Valeur", "—" if value is None else f"{value}{UNITS.get(param, '')}")]
    if kind == "critical":
        rows.append(("Sens", DIRECTIONS.get(event.get("details"), "—")))
    rows.append(("Heure (Paris)", mail_paris_time(event["at"])))
    mail_send(to, "Fumée ou gaz détecté" if kind == "smoke_gas" else "Seuil critique dépassé", rows)


def mail_intrusion_send(to, at, jpeg):
    rows = [("Heure (Paris)", mail_paris_time(at))] + ([("Photo de détection", "indisponible")] if jpeg is None else [])
    mail_send(to, "Intrusion détectée", rows, jpeg)


# Intrusion : photo déjà rattachée au dernier presence_detected = envoi aussitôt ; sinon attente de la photo
# (mail_intrusion_flush appelé par upload.py) ou de la fin des 20 s.
def mail_on_intrusion(db):
    global intrusion_timer, intrusion_at, intrusion_to
    to = mail_recipient(db, "intrusion")
    if to is None:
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
        mail_intrusion_send(to, at, jpeg)
        return
    with intrusion_lock:
        intrusion_at = at
        intrusion_to = to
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
        at, to = intrusion_at, intrusion_to
    mail_intrusion_send(to, at, jpeg)
