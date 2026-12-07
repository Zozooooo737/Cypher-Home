# Authentification (auth.py, RULES de setup_account.py) : hachage, sessions, blocage, saisies ; ni base ni HTTP.
# L'horloge (time.monotonic) est remplacée pour tester expiration et blocage sans attendre.
import pytest
from pydantic import ValidationError
import auth
from setup_account import RULES

PASSWORD = "mot-de-passe-de-test"
USER = {"username": "admin", "password_hash": auth.auth_hash(PASSWORD)}


@pytest.fixture(autouse=True)
def clock(monkeypatch):
    monkeypatch.setattr(auth, "sessions", {})
    monkeypatch.setattr(auth, "failures", 0)
    monkeypatch.setattr(auth, "locked_until", 0.0)
    now = [1000.0]
    monkeypatch.setattr(auth.time, "monotonic", lambda: now[0])
    return now


def test_good_password_gives_session():
    assert auth.auth_session_valid(auth.auth_login(USER, PASSWORD))


@pytest.mark.parametrize("user, password", [(USER, "mauvais-mot-de-passe"), (None, PASSWORD)])
def test_wrong_credentials_refused(user, password):
    assert auth.auth_login(user, password) is None


def test_session_expires_after_8_hours(clock):
    token = auth.auth_login(USER, PASSWORD)
    clock[0] += auth.SESSION_SECONDS - 1
    assert auth.auth_session_valid(token)
    clock[0] += 1
    assert not auth.auth_session_valid(token)


def test_logout_ends_session():
    token = auth.auth_login(USER, PASSWORD)
    auth.auth_logout(token)
    assert not auth.auth_session_valid(token)


@pytest.mark.parametrize("token", [None, "", "jeton-invente"])
def test_unknown_session_refused(token):
    assert not auth.auth_session_valid(token)


# 5e échec : connexion bloquée 60 s, même avec le bon mot de passe ; débloquée ensuite.
def test_lock_after_5_failures(clock):
    for _ in range(auth.MAX_FAILURES):
        assert auth.auth_login(USER, "mauvais-mot-de-passe") is None
    with pytest.raises(auth.AuthLocked):
        auth.auth_login(USER, PASSWORD)
    clock[0] += auth.LOCK_SECONDS - 1
    with pytest.raises(auth.AuthLocked):
        auth.auth_login(USER, PASSWORD)
    clock[0] += 1
    assert auth.auth_login(USER, PASSWORD) is not None


def test_success_resets_failures():
    for _ in range(auth.MAX_FAILURES - 1):
        auth.auth_login(USER, "mauvais-mot-de-passe")
    auth.auth_login(USER, PASSWORD)
    for _ in range(auth.MAX_FAILURES - 1):
        auth.auth_login(USER, "mauvais-mot-de-passe")
    assert auth.auth_login(USER, PASSWORD) is not None


@pytest.mark.parametrize("body", [
    {"username": "admin"},
    {"username": "admin", "password": PASSWORD, "role": "admin"},
    {"username": "admin", "password": "x" * 129},
    {"username": "", "password": PASSWORD},
    {"username": "admin", "password": 123},
])
def test_credentials_rejected(body):
    with pytest.raises(ValidationError):
        auth.Credentials.model_validate(body)


@pytest.mark.parametrize("field, value", [
    ("username", "admin"), ("username", "x" * 64), ("password", "x" * 12), ("password", "x" * 128),
    ("pin", "1234"), ("email", "proprietaire@example.com"),
])
def test_setup_accepted(field, value):
    assert RULES[field][1](value)


@pytest.mark.parametrize("field, value", [
    ("username", ""), ("username", "x" * 65), ("password", "x" * 11), ("password", "x" * 129),
    ("pin", "1235"), ("pin", "123"), ("pin", "12345"),
    ("email", "proprietaire"), ("email", "a@b"), ("email", "a b@example.com"), ("email", "x" * 250 + "@a.fr"),
])
def test_setup_rejected(field, value):
    assert not RULES[field][1](value)
