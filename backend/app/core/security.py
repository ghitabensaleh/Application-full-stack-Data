"""Hachage des mots de passe (PBKDF2-HMAC-SHA256) et jetons d'accès (JWT HS256)."""

import hashlib
import hmac
import secrets
from datetime import datetime, timedelta, timezone

import jwt  # PyJWT

from app.core.config import settings

ALGORITHM = "pbkdf2_sha256"
ITERATIONS = 600_000
SALT_BYTES = 16
JWT_ALGORITHM = "HS256"


def hash_password(password: str) -> str:
    # secrets et non random : le sel doit être imprévisible.
    salt = secrets.token_bytes(SALT_BYTES)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, ITERATIONS)
    # Format auto-descriptif : algorithme$coût$sel$condensat.
    return f"{ALGORITHM}${ITERATIONS}${salt.hex()}${dk.hex()}"


def verify_password(plain: str, stored: str) -> bool:
    try:
        algorithm, iterations, salt_hex, hash_hex = stored.split("$")
        salt, expected = bytes.fromhex(salt_hex), bytes.fromhex(hash_hex)
        iterations = int(iterations)  # relu dans la chaîne stockée, pas dans la constante
    except ValueError:
        return False  # condensat malformé (ex. "x") : connexion refusée, pas d'erreur 500
    if algorithm != ALGORITHM or iterations <= 0:
        return False
    dk = hashlib.pbkdf2_hmac("sha256", plain.encode(), salt, iterations)
    return hmac.compare_digest(dk, expected)  # temps constant : pas d'attaque temporelle


def create_access_token(user_id: int) -> str:
    now = datetime.now(timezone.utc)
    # Payload minimal : il est lisible par tous (base64), rien de sensible n'y entre.
    payload = {
        "sub": str(user_id),  # la spécification impose une chaîne
        "iat": now,
        "exp": now + timedelta(minutes=settings.jwt_expire_minutes),
    }
    return jwt.encode(payload, settings.jwt_secret, algorithm=JWT_ALGORITHM)


def decode_access_token(token: str) -> int:
    """Lève jwt.PyJWTError (signature, expiration…), KeyError ou ValueError si invalide."""
    # Liste explicite d'algorithmes : jamais confiance au champ "alg" du jeton ("none"…).
    # exp est vérifiée par jwt.decode, et rendue obligatoire.
    payload = jwt.decode(
        token,
        settings.jwt_secret,
        algorithms=[JWT_ALGORITHM],
        options={"require": ["exp", "iat", "sub"]},
    )
    return int(payload["sub"])
