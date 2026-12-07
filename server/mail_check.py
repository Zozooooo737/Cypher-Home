# Test manuel de l'envoi SMTP (P7.5) vers le courriel du compte : python mail_check.py [photo.jpg]
import sys
from pathlib import Path
from db.database import db_connect, db_get_account
from mail import mail_send

jpeg = Path(sys.argv[1]).read_bytes() if len(sys.argv) > 1 else None
mail_send(db_get_account(db_connect())["email"], "Courriel de test", [("Envoi", "serveur Cypher Home")], jpeg).join()
print("[mail] fin du test")
