# Authentification (auth.py, create_user_check) : hachage, sessions, blocage, saisies ; ni base ni HTTP.
# L'horloge (time.monotonic) est remplacée pour tester expiration et blocage sans attendre.
import pytest
from pydantic import ValidationError
import auth
from create_user import create_user_check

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


def test_create_user_accepted():
    assert create_user_check("admin", "x" * 12, "1234") is None


@pytest.mark.parametrize("username, password, pin", [
    ("", "x" * 12, "1234"),
    ("admin", "x" * 11, "1234"),
    ("admin", "x" * 129, "1234"),
    ("admin", "x" * 12, "1235"),
    ("admin", "x" * 12, "123"),
    ("admin", "x" * 12, "12345"),
])
def test_create_user_rejected(username, password, pin):
    assert create_user_check(username, password, pin) is not None
