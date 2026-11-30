# Test manuel de l'envoi SMTP (P7.5) : python mail_check.py [photo.jpg]
import sys
from pathlib import Path
from mail import mail_send

jpeg = Path(sys.argv[1]).read_bytes() if len(sys.argv) > 1 else None
mail_send("Courriel de test", [("Envoi", "serveur Cypher Home")], jpeg).join()
print("[mail] fin du test")
