# Test manuel de l'envoi SMTP (P7.5, sous-étape 1) : python mail_check.py [photo.jpg]
import sys
from pathlib import Path
from mail import mail_send

jpeg = Path(sys.argv[1]).read_bytes() if len(sys.argv) > 1 else None
mail_send("Cypher Home : courriel de test", "Courriel de test du serveur Cypher Home.", jpeg).join()
print("[mail] fin du test")
