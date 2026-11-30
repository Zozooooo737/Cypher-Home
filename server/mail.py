# Courriel d'alerte (P7.5, BONUS) : Gmail en SMTP sur SSL (port 465), mot de passe d'application et adresses dans
# server/.env. Envoi dans un fil à part (ne bloque ni MQTT ni /upload) ; échec = une ligne en console, sans nouvel essai.
import os
import smtplib
import threading
from email.message import EmailMessage
from pathlib import Path
from dotenv import load_dotenv

SMTP_HOST = "smtp.gmail.com"
SMTP_PORT = 465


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
