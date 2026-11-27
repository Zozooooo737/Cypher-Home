# Création ou remplacement du compte unique du dashboard (D7, users) : identifiant, mot de passe et PIN,
# saisis sans affichage puis hachés en Argon2id. Rien n'est écrit dans .env.
# Lancement depuis la racine du dépôt (MongoDB démarré) : server\.venv\Scripts\python server\create_user.py
import re
import sys
from datetime import datetime, timezone
from getpass import getpass
from auth import auth_hash
from db.database import db_connect, db_save_user

MIN_PASSWORD_LENGTH = 12


# Identifiant de 1 à 64 caractères, mot de passe de 12 à 128 caractères (bornes de la connexion), PIN de 4 chiffres
# parmi 1 à 4 (boutons de la carte) ; renvoie le motif du refus, ou None.
def create_user_check(username, password, pin):
    if not 1 <= len(username) <= 64:
        return "identifiant de 1 a 64 caracteres"
    if not MIN_PASSWORD_LENGTH <= len(password) <= 128:
        return f"mot de passe de {MIN_PASSWORD_LENGTH} a 128 caracteres"
    if not re.fullmatch("[1-4]{4}", pin):
        return "PIN de 4 chiffres parmi 1 a 4"
    return None


if __name__ == "__main__":
    username = input("Identifiant : ").strip()
    password = getpass(f"Mot de passe ({MIN_PASSWORD_LENGTH} caracteres au moins) : ")
    if getpass("Mot de passe, confirmation : ") != password:
        sys.exit("mots de passe differents, rien n'est enregistre")
    pin = getpass("PIN (4 chiffres parmi 1 a 4) : ")
    error = create_user_check(username, password, pin)
    if error is not None:
        sys.exit(f"{error}, rien n'est enregistre")
    db_save_user(db_connect(), {
        "username": username,
        "password_hash": auth_hash(password),
        "pin_hash": auth_hash(pin),
        "created_at": datetime.now(timezone.utc),
    })
    print(f"compte {username} enregistre (l'ancien compte est remplace)")
