# Authentification du dashboard (P5.3) : compte unique (users), mot de passe haché en Argon2id,
# sessions par jeton aléatoire gardées en mémoire, cookie HttpOnly + SameSite=Strict valable 8 h,
# 5 échecs consécutifs = connexion bloquée 60 s (DECISIONS.md, « Authentification (P5.3) »).
import math
import secrets
import threading
import time
from urllib.parse import parse_qs
from argon2 import PasswordHasher
from argon2.exceptions import VerificationError
from fastapi import APIRouter, HTTPException, Request, Response
from fastapi.responses import PlainTextResponse, RedirectResponse
from pydantic import BaseModel, ConfigDict, Field, ValidationError
from starlette.concurrency import run_in_threadpool
from db.database import db_get_user

COOKIE_NAME = "cypherhome_session"
SESSION_SECONDS = 8 * 3600
MAX_FAILURES = 5
LOCK_SECONDS = 60
FORM_MAX_BYTES = 1024

hasher = PasswordHasher()
# Haché d'un secret aléatoire : vérifié quand l'identifiant est inconnu, pour que la durée de réponse ne le révèle pas.
DUMMY_HASH = hasher.hash(secrets.token_urlsafe(32))

# Jeton de session -> instant d'expiration (time.monotonic) ; perdus au redémarrage du serveur.
sessions = {}
failures = 0
locked_until = 0.0
# Une connexion à la fois : des essais envoyés en parallèle ne contournent pas le blocage.
login_lock = threading.Lock()

router = APIRouter(prefix="/api")
# Formulaire de la page /login du dashboard (P7.1), hors de /api.
form_router = APIRouter()


class AuthLocked(Exception):
    pass


# Identifiants reçus : longueurs bornées (le hachage d'un texte énorme coûterait cher), champ inconnu refusé.
class Credentials(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    username: str = Field(min_length=1, max_length=64)
    password: str = Field(min_length=1, max_length=128)


def auth_hash(secret):
    return hasher.hash(secret)


# Vérifie le mot de passe du compte (None = identifiant inconnu) ; renvoie un jeton, None si refusé.
# Lève AuthLocked (secondes restantes) pendant un blocage ; le 5e échec consécutif bloque 60 s, un succès remet le compteur à zéro.
def auth_login(user, password):
    global failures, locked_until
    with login_lock:
        now = time.monotonic()
        if now < locked_until:
            raise AuthLocked(math.ceil(locked_until - now))
        try:
            hasher.verify(DUMMY_HASH if user is None else user["password_hash"], password)
        except VerificationError:
            failures += 1
            if failures >= MAX_FAILURES:
                failures = 0
                locked_until = now + LOCK_SECONDS
            return None
        failures = 0
        token = secrets.token_urlsafe(32)
        sessions[token] = now + SESSION_SECONDS
        return token


def auth_session_valid(token):
    expiry = sessions.get(token)
    if expiry is None:
        return False
    if time.monotonic() >= expiry:
        del sessions[token]
        return False
    return True


def auth_logout(token):
    sessions.pop(token, None)


# Dépendance des routes protégées : 401 sans session valide.
def auth_required(request: Request):
    if not auth_session_valid(request.cookies.get(COOKIE_NAME)):
        raise HTTPException(401, "connexion requise")


# Même message que l'identifiant ou le mot de passe soit faux.
@router.post("/login")
def login(request: Request, response: Response, credentials: Credentials):
    user = db_get_user(request.app.state.db, credentials.username)
    try:
        token = auth_login(user, credentials.password)
    except AuthLocked:
        raise HTTPException(429, f"trop d'essais, connexion bloquee {LOCK_SECONDS} s")
    if token is None:
        raise HTTPException(401, "identifiant ou mot de passe incorrect")
    response.set_cookie(COOKIE_NAME, token, max_age=SESSION_SECONDS, httponly=True, samesite="strict")
    return {"detail": "connecte"}


# Formulaire de /login : corps de 1 ko au plus, refusé avant décodage (413), puis mêmes règles que /api/login.
# Succès : cookie de session et retour à / ; échec : retour à /login avec un code (bad, ou locked et la durée).
@form_router.post("/login")
async def login_form(request: Request):
    body = b""
    async for chunk in request.stream():
        body += chunk
        if len(body) > FORM_MAX_BYTES:
            return PlainTextResponse("formulaire trop grand", status_code=413)
    fields = parse_qs(body.decode(errors="replace"))
    try:
        credentials = Credentials(username=fields.get("username", [""])[0], password=fields.get("password", [""])[0])
    except ValidationError:
        return RedirectResponse("/login?error=bad", status_code=303)
    user = await run_in_threadpool(db_get_user, request.app.state.db, credentials.username)
    try:
        token = await run_in_threadpool(auth_login, user, credentials.password)
    except AuthLocked as locked:
        return RedirectResponse(f"/login?error=locked&wait={locked.args[0]}", status_code=303)
    if token is None:
        return RedirectResponse("/login?error=bad", status_code=303)
    response = RedirectResponse("/", status_code=303)
    response.set_cookie(COOKIE_NAME, token, max_age=SESSION_SECONDS, httponly=True, samesite="strict")
    return response


@router.post("/logout")
def logout(request: Request, response: Response):
    auth_logout(request.cookies.get(COOKIE_NAME))
    response.delete_cookie(COOKIE_NAME, httponly=True, samesite="strict")
    return {"detail": "deconnecte"}
