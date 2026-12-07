# Mise en service de Cypher Home chez un nouveau client : remise à zéro facultative de la base (mesures, événements,
# photos, compte supprimés ; réglages par défaut), puis création du compte unique (D7, users) : identifiant, courriel
# des alertes, mot de passe et PIN hachés en Argon2id. Rien n'est écrit avant la validation du récapitulatif ; rien
# dans .env. Lancement depuis la racine du dépôt, serveur arrêté et MongoDB démarré :
# server\.venv\Scripts\python server\setup_account.py
import re
import socket
import sys
from datetime import datetime, timezone
from getpass import getpass
from auth import auth_hash
from db.database import db_connect, db_reset, db_save_user

MIN_PASSWORD_LENGTH = 12
SERVER_PORT = 8000
# Couleurs ANSI (terminal de VS Code, Windows Terminal).
CYAN, GREEN, RED, DIM, BOLD, RESET = "\033[96m", "\033[92m", "\033[91m", "\033[2m", "\033[1m", "\033[0m"
# Saisies : motif du refus et test. Identifiant et mot de passe aux bornes de la connexion, PIN sur les 4 boutons.
RULES = {
    "username": ("1 à 64 caractères", lambda v: 1 <= len(v) <= 64),
    "email": ("adresse de la forme nom@domaine.fr",
              lambda v: len(v) <= 254 and re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", v) is not None),
    "password": (f"{MIN_PASSWORD_LENGTH} à 128 caractères", lambda v: MIN_PASSWORD_LENGTH <= len(v) <= 128),
    "pin": ("4 chiffres parmi 1 à 4", lambda v: re.fullmatch("[1-4]{4}", v) is not None),
}


# Serveur en marche = refus, fin du script : ses sessions (gardées en mémoire) ne sont fermées, et la config par défaut
# envoyée à la carte, qu'à son redémarrage. Vérifié au début et avant l'écriture (serveur démarré pendant la saisie).
def setup_account_require_stopped():
    try:
        socket.create_connection(("127.0.0.1", SERVER_PORT), timeout=1).close()
    except OSError:
        return
    sys.exit(f"\n  {RED}Serveur en marche : l'arrêter avant la mise en service.{RESET}\n")


def setup_account_step(number, title):
    print(f"\n{CYAN}{BOLD}[{number}/4] {title}{RESET}")


# Redemande jusqu'à une saisie conforme à RULES[field] ; hidden = saisie sans affichage.
def setup_account_ask(label, field, hidden=False):
    error, valid = RULES[field]
    while True:
        value = getpass(f"  {label} : ") if hidden else input(f"  {label} : ").strip()
        if valid(value):
            return value
        print(f"  {RED}x {error}{RESET}")


def setup_account_yes(question):
    return input(f"  {question} (o/N) : ").strip().lower() == "o"


def setup_account_main():
    print(f"{CYAN}{BOLD}\n  ╔════════════════════════════════════════╗\n"
          f"  ║    CYPHER HOME  ·  Mise en service     ║\n"
          f"  ╚════════════════════════════════════════╝{RESET}")
    setup_account_require_stopped()

    setup_account_step(1, "Remise à zéro")
    print(f"  {DIM}Supprime mesures, événements, photos et compte ; remet les réglages par défaut.{RESET}")
    reset = setup_account_yes("Remettre l'appareil à zéro ?")
    if reset and input(f"  Taper {BOLD}EFFACER{RESET} pour confirmer : ").strip() != "EFFACER":
        reset = False
        print(f"  {DIM}remise à zéro annulée{RESET}")

    setup_account_step(2, "Compte du propriétaire")
    username = setup_account_ask("Identifiant", "username")
    email = setup_account_ask("Courriel des alertes", "email")

    setup_account_step(3, "Secrets")
    while True:
        password = setup_account_ask(f"Mot de passe ({MIN_PASSWORD_LENGTH} caractères au moins)", "password", True)
        if getpass("  Mot de passe, confirmation : ") == password:
            break
        print(f"  {RED}x mots de passe différents{RESET}")
    pin = setup_account_ask("PIN (4 chiffres parmi 1 à 4)", "pin", True)

    setup_account_step(4, "Récapitulatif")
    for label, value in [("Identifiant", username), ("Courriel", email), ("Mot de passe", "********"),
                         ("PIN", "****"), ("Remise à zéro", f"{RED}OUI{RESET}" if reset else "non")]:
        print(f"  {label} {'.' * (16 - len(label))} {value}")
    if not setup_account_yes("Enregistrer ?"):
        sys.exit("  rien n'est enregistré")
    setup_account_require_stopped()

    db = db_connect()
    if reset:
        deleted = db_reset(db)
        print(f"  Base vidée : {deleted['measures']} mesures, {deleted['events']} événements, "
              f"{deleted['images']} photos ; réglages par défaut")
    db_save_user(db, {
        "username": username,
        "email": email,
        "password_hash": auth_hash(password),
        "pin_hash": auth_hash(pin),
        "created_at": datetime.now(timezone.utc),
    })
    print(f"  Compte {BOLD}{username}{RESET} enregistré{'' if reset else ' (ancien compte remplacé)'}\n\n"
          f"  {GREEN}{BOLD}Cypher Home est prêt.{RESET}\n")


if __name__ == "__main__":
    try:
        setup_account_main()
    except KeyboardInterrupt:
        sys.exit("\n  abandon, rien n'est enregistré")
